import numpy as np


def rref(A, b):

    rows, cols = A.shape
    M = np.column_stack((A, b)).astype(np.uint8)

    rank = 0
    pivot_cols = []

    for col in range(cols):

        candidates = np.flatnonzero(M[rank:, col])

        if candidates.size == 0:
            continue

        pivot = rank + candidates[0]

        M[[rank, pivot]] = M[[pivot, rank]]

        mask = M[:, col] == 1
        mask[rank] = False

        M[mask] ^= M[rank]

        pivot_cols.append(col)
        rank += 1

    inconsistent = (
        ~M[:, :-1].any(axis=1) &
        (M[:, -1] == 1)
    ).any()

    return M, np.array(pivot_cols, dtype=int), inconsistent


def particular_solution(M, pivot_cols):

    cols = M.shape[1] - 1
    rank = len(pivot_cols)

    particular = np.zeros(cols, dtype=np.uint8)

    particular[pivot_cols] = M[:rank, -1]

    return particular


def nullspace(M, pivot_cols):

    cols = M.shape[1] - 1
    rank = len(pivot_cols)

    free_cols = np.setdiff1d(np.arange(cols), pivot_cols)
    d = len(free_cols)

    basis = np.zeros((d, cols), dtype=np.uint8)

    basis[:, free_cols] = np.eye(d, dtype=np.uint8)
    basis[:, pivot_cols] = M[:rank, free_cols].T

    return basis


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


if __name__ == "__main__":

    A = np.array([
        [1, 1, 1],
        [0, 1, 1]
    ], dtype=np.uint8)

    b = np.array([1, 0], dtype=np.uint8)

    M, pivot_cols, inconsistent = rref(A, b)

    print(M)
    print("Pivot columns:", pivot_cols)
    print("Inconsistent:", inconsistent)

    if not inconsistent:
        particular = particular_solution(M, pivot_cols)

        print("Particular solution:", particular)

        assert np.array_equal((A @ particular) % 2, b)


    basis = nullspace(M, pivot_cols)

    print("Null-space basis:")
    print(basis)

    assert np.all((A @ basis.T) % 2 == 0)