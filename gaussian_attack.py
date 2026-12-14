import numpy as np

from pathlib import Path
from numpy.lib.stride_tricks import sliding_window_view


def bytes_to_bits(data):
    return np.unpackbits(
        np.frombuffer(data, dtype=np.uint8)
    )


def extract_keystream(ciphertext):
    header = np.frombuffer(b"%PDF-", dtype=np.uint8)

    encrypted_header = np.frombuffer(
        ciphertext[:len(header)],
        dtype=np.uint8
    )

    return np.unpackbits(encrypted_header ^ header)

def build_system(keystream, L):
    windows = sliding_window_view(keystream, L + 1)

    A = windows[:, :-1]
    b = windows[:, -1]

    return A, b

def build_systems(keystreams, L):

    windows = sliding_window_view(
        keystreams, L + 1, axis=1
    )

    A = windows[:, :, :-1]
    b = windows[:, :, -1]

    return A, b

def solve_gf2(A, b):
    rows, cols = A.shape

    M = np.column_stack((A, b)).astype(np.uint8)

    rank = 0

    for col in range(cols):
        candidates = np.flatnonzero(M[rank:, col])

        if candidates.size == 0:
            continue

        pivot = rank + candidates[0]

        M[[rank, pivot]] = M[[pivot, rank]]

        mask = M[:, col] == 1
        mask[rank] = False

        M[mask] ^= M[rank]

        rank += 1

    # Check for inconsistent equations
    inconsistent = (
        ~M[:, :-1].any(axis=1)
        & (M[:, -1] == 1)
    )

    if inconsistent.any():
        return None, rank

    # Check whether the solution is unique
    if rank < cols:
        return None, rank

    return M[:cols, -1].copy(), rank

def solve_gf2_batch(A, b):

    samples, rows, cols = A.shape

    M = np.concatenate(
        (A, b[:, :, None]), axis=2
    ).astype(np.uint8)

    rank = np.zeros(samples, dtype=int)

    row_ids = np.arange(rows)

    for col in range(cols):

        candidates = (
            (M[:, :, col] == 1) &
            (row_ids[None, :] >= rank[:, None])
        )

        active = np.flatnonzero(
            candidates.any(axis=1)
        )

        if active.size == 0:
            continue

        pivot = np.argmax(
            candidates[active], axis=1
        )

        target = rank[active]

        # Swap rows
        temp = M[active, target].copy()

        M[active, target] = M[active, pivot]
        M[active, pivot] = temp

        # Identify rows to eliminate
        mask = M[active, :, col] == 1

        mask[np.arange(active.size), target] = False

        # Eliminate using XOR
        M[active] ^= (
            mask[:, :, None] *
            M[active, target][:, None, :]
        )

        rank[active] += 1

    inconsistent = (
        (~M[:, :, :-1].any(axis=2)) &
        (M[:, :, -1] == 1)
    ).any(axis=1)

    unique = (rank == cols) & ~inconsistent

    coefficients = np.zeros(
        (samples, cols), dtype=np.uint8
    )

    coefficients[unique] = M[unique, :cols, -1]

    return coefficients, rank, unique

def reconstruct_lfsr(keystream):
    N = keystream.size

    for L in range(1, N // 2 + 1):
        A, b = build_system(keystream, L)

        coefficients, rank = solve_gf2(A, b)

        if coefficients is not None:
            return L, coefficients

    return None, None

def validate_recurrence(keystream, coefficients):
    L = coefficients.size

    A, b = build_system(keystream, L)

    predicted = (A @ coefficients) % 2

    return np.array_equal(predicted, b)

def measure_reconstruction(keystream):
    N = keystream.size

    for n in range(2, N + 1):
        L, coefficients = reconstruct_lfsr(
            keystream[:n]
        )

        if coefficients is None:
            continue

        if validate_recurrence(keystream, coefficients):
            return n, L, coefficients

    return None, None, None




if __name__ == "__main__":
    ciphertext = Path("encrypted.bin").read_bytes()

    keystream = extract_keystream(ciphertext)

    n, L, coefficients = measure_reconstruction(keystream)

    if coefficients is None:
        print("Insufficient information.")

    else:
        print("Linear complexity:", L)
        print("Coefficients:", coefficients)
        print("Initial state:", keystream[:L])
        print("Reconstruction bits:", n)
        print("Validation bits:", keystream.size - n)
        print("Total observed bits:", keystream.size)