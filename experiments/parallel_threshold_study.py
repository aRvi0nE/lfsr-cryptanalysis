import os

# Prevent nested numerical-library parallelism
os.environ["OPENBLAS_NUM_THREADS"] = "1"
os.environ["OMP_NUM_THREADS"] = "1"
os.environ["MKL_NUM_THREADS"] = "1"

import csv
import numpy as np

from time import perf_counter
from multiprocessing import get_context
from concurrent.futures import ProcessPoolExecutor, as_completed

from lfsr_breaker.cipher import xor_bytes
from lfsr_breaker.attacks.gaussian_attack import extract_keystream, build_system
from lfsr_breaker.gf2 import rref, particular_solution, nullspace
from experiments.threshold_study import evaluate_thresholds
from lfsr_breaker.paths import ORIGINAL_PDF, RESULTS_DIR, PARALLEL_THRESHOLD_CSV


MIN_N = 21
MAX_N = 32

TRIALS = 150
MAX_ATTEMPTS = 4096
MAX_THRESHOLD = 27

WORKERS = 6
SEED = 123

ORIGINAL = None


def initialize_worker():

    global ORIGINAL

    ORIGINAL = ORIGINAL_PDF.read_bytes()

    # Compile Numba before starting the experiments
    xor_bytes(b"\x00", [1, 0], [1, 1])


def sample_candidates(particular, basis, rng):

    d = basis.shape[0]

    total = 2**d

    count = min(total, MAX_ATTEMPTS)

    if total <= MAX_ATTEMPTS:

        ids = rng.permutation(total)

    else:

        selected = set()
        ids = []

        while len(ids) < count:

            candidate = int(rng.integers(0, total))

            if candidate not in selected:

                selected.add(candidate)
                ids.append(candidate)

    ids = np.asarray(ids, dtype=np.int64)

    shifts = np.arange(d - 1, -1, -1)

    combinations = (
        (ids[:, None] >> shifts) & 1
    ).astype(np.uint8)

    candidates = (particular + combinations @ basis) % 2

    return candidates, total


def run_trial(n, trial):

    rng = np.random.default_rng(
        np.random.SeedSequence([SEED, n, trial])
    )

    coefficients = rng.integers(
        0, 2, size=n, dtype=np.uint8
    )

    state = rng.integers(
        0, 2, size=n, dtype=np.uint8
    )

    while not state.any():

        state = rng.integers(
            0, 2, size=n, dtype=np.uint8
        )

    ciphertext = xor_bytes(
        ORIGINAL,
        state,
        coefficients
    )

    keystream = extract_keystream(ciphertext)

    if n == keystream.size:

        A = np.empty((0, n), dtype=np.uint8)
        b = np.empty(0, dtype=np.uint8)

    else:

        A, b = build_system(keystream, L=n)

    M, pivot_cols, inconsistent = rref(A, b)

    assert not inconsistent

    particular = particular_solution(M, pivot_cols)
    basis = nullspace(M, pivot_cols)

    candidates, total = sample_candidates(
        particular,
        basis,
        rng
    )

    accepted = evaluate_thresholds(
        ciphertext,
        candidates,
        keystream[:n],
        MAX_THRESHOLD
    )

    results = []

    for threshold, result in accepted.items():

        plaintext, score, attempts, elapsed = result

        if plaintext is None:

            if len(candidates) == total:
                outcome = "space_exhausted"
            else:
                outcome = "budget_exhausted"

        elif plaintext == ORIGINAL:
            outcome = "correct"

        else:
            outcome = "false_acceptance"

        results.append({
            "trial": trial,
            "n": n,
            "rank": len(pivot_cols),
            "nullity": basis.shape[0],
            "total_candidates": total,
            "candidate_budget": len(candidates),
            "threshold": threshold,
            "accepted_score": score,
            "attempts": attempts,
            "coverage": attempts / total,
            "elapsed_seconds": elapsed,
            "outcome": outcome
        })

    return results


if __name__ == "__main__":

    if not 1 <= MIN_N <= MAX_N <= 40:
        raise ValueError("Register lengths must be between 1 and 40")

    RESULTS_DIR.mkdir(exist_ok=True)

    tasks = [
        (n, trial)
        for n in range(MIN_N, MAX_N + 1)
        for trial in range(1, TRIALS + 1)
    ]

    start = perf_counter()

    with open(
        PARALLEL_THRESHOLD_CSV,
        "w",
        newline=""
    ) as file:

        writer = None

        with ProcessPoolExecutor(
            max_workers=WORKERS,
            initializer=initialize_worker,
            mp_context=get_context("spawn")
        ) as executor:

            futures = [
                executor.submit(run_trial, n, trial)
                for n, trial in tasks
            ]

            for completed, future in enumerate(
                as_completed(futures),
                start=1
            ):

                results = future.result()

                if writer is None:

                    writer = csv.DictWriter(
                        file,
                        fieldnames=results[0].keys()
                    )

                    writer.writeheader()

                writer.writerows(results)

                file.flush()

                print(
                    f"Completed {completed}/{len(tasks)} | "
                    f"n={results[0]['n']} | "
                    f"Trial={results[0]['trial']} | "
                    f"Elapsed={perf_counter()-start:.1f}s",
                    flush=True
                )

    print(f"Total time: {perf_counter()-start:.2f}s")