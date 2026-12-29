import numpy as np

from numpy.lib.stride_tricks import sliding_window_view

from lfsr_breaker.gf2 import solve_gf2, solve_gf2_batch
from lfsr_breaker.paths import ENCRYPTED_FILE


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
    ciphertext = ENCRYPTED_FILE.read_bytes()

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