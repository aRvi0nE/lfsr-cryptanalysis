import numpy as np


rng = np.random.default_rng(42)


def generate_configurations(n, samples=10000):

    total = 2**n * (2**n - 1)

    if total <= samples:

        coefficient_ids = np.repeat(
            np.arange(2**n),
            2**n - 1
        )

        state_ids = np.tile(
            np.arange(1, 2**n),
            2**n
        )

    else:

        coefficient_ids = rng.integers(
            0, 2**n, size=samples
        )

        state_ids = rng.integers(
            1, 2**n, size=samples
        )

    shifts = np.arange(n - 1, -1, -1)

    coefficients = (
        (coefficient_ids[:, None] >> shifts) & 1
    ).astype(np.uint8)

    states = (
        (state_ids[:, None] >> shifts) & 1
    ).astype(np.uint8)

    return coefficients, states


def generate_keystreams(coefficients, states, N=40):

    samples, n = states.shape

    streams = np.empty((samples, N), dtype=np.uint8)

    streams[:, :n] = states

    for i in range(n, N):

        streams[:, i] = (
            np.sum(
                streams[:, i-n:i] * coefficients,
                axis=1
            ) % 2
        )

    return streams


if __name__ == "__main__":

    from lfsr_breaker.attacks.gaussian_attack import build_systems
    from lfsr_breaker.gf2 import solve_gf2_batch
    from time import perf_counter
    from lfsr_breaker.paths import RESULTS_DIR, COMPLEXITY_CSV
    import pandas as pd

    results = []

    for n in range(2, 21):

        start = perf_counter()

        coefficients, states = generate_configurations(
            n=n,
            samples=10000
        )

        streams = generate_keystreams(
            coefficients, states
        )

        A, b = build_systems(streams, L=n)

        recovered, rank, unique = solve_gf2_batch(A, b)

        assert np.array_equal(
            recovered[unique],
            coefficients[unique]
        )

        reduction = (n - rank) / n * 100

        results.append(pd.DataFrame({
            "n": n,
            "L": rank,
            "ratio": rank / n,
            "deficit": n - rank,
            "reduction": reduction,
            "reduced": rank < n
        }))

        elapsed = perf_counter() - start

        print(
            f"n = {n:2d} | "
            f"Samples = {len(rank):5d} | "
            f"Mean L = {rank.mean():6.3f} | "
            f"Reduced = {100 * np.mean(rank < n):6.2f}% | "
            f"Mean reduction = {reduction.mean():6.2f}% | "
            f"Time = {elapsed:.3f}s"
        )

    df = pd.concat(results, ignore_index=True)

    RESULTS_DIR.mkdir(exist_ok=True)

    df.to_csv(
        COMPLEXITY_CSV,
        index=False
    )