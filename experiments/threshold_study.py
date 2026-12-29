from time import perf_counter

import numpy as np
import pandas as pd

from lfsr_breaker.cipher import xor_bytes
from lfsr_breaker.attacks.gaussian_attack import extract_keystream, build_system
from lfsr_breaker.gf2 import rref, particular_solution, nullspace
from lfsr_breaker.attacks.nullspace_attack import generate_candidates, score_plaintext
from lfsr_breaker.paths import ORIGINAL_PDF, RESULTS_DIR, THRESHOLD_CSV


rng = np.random.default_rng(123)


def evaluate_thresholds(ciphertext, candidates, state, max_threshold):

    accepted = {}

    next_threshold = 1

    start = perf_counter()

    for attempt, coefficients in enumerate(candidates, start=1):

        plaintext = xor_bytes(
            ciphertext,
            state,
            coefficients
        )

        score = score_plaintext(plaintext)

        elapsed = perf_counter() - start

        if score >= next_threshold:

            for threshold in range(
                next_threshold,
                min(score, max_threshold) + 1
            ):
                accepted[threshold] = (
                    plaintext,
                    score,
                    attempt,
                    elapsed
                )

            next_threshold = score + 1

        if next_threshold > max_threshold:
            break

    elapsed = perf_counter() - start

    for threshold in range(next_threshold, max_threshold + 1):

        accepted[threshold] = (
            None,
            None,
            len(candidates),
            elapsed
        )

    return accepted

if __name__ == "__main__":

    n = 24
    trials = 100
    max_threshold = 27

    original = ORIGINAL_PDF.read_bytes()

    results = []

    for trial in range(1, trials + 1):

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
            original,
            state,
            coefficients
        )

        keystream = extract_keystream(ciphertext)

        A, b = build_system(keystream, L=n)

        M, pivot_cols, inconsistent = rref(A, b)

        assert not inconsistent

        particular = particular_solution(M, pivot_cols)
        basis = nullspace(M, pivot_cols)

        candidates = generate_candidates(particular, basis)

        accepted = evaluate_thresholds(
            ciphertext,
            candidates,
            keystream[:n],
            max_threshold
        )

        for threshold, result in accepted.items():

            plaintext, score, attempts, elapsed = result

            if plaintext is None:
                outcome = "no_acceptance"

            elif plaintext == original:
                outcome = "correct"

            else:
                outcome = "false_acceptance"

            results.append({
                "trial": trial,
                "n": n,
                "nullity": basis.shape[0],
                "total_candidates": len(candidates),
                "threshold": threshold,
                "accepted_score": score,
                "attempts": attempts,
                "elapsed_seconds": elapsed,
                "outcome": outcome
            })

        print(
            f"Trial {trial}/{trials} | "
            f"Candidates: {len(candidates)}"
        )

    df = pd.DataFrame(results)

    RESULTS_DIR.mkdir(exist_ok=True)

    df.to_csv(THRESHOLD_CSV, index=False)

    print("Study completed.")