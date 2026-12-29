from lfsr_breaker.attacks.gaussian_attack import extract_keystream, build_system
from lfsr_breaker.gf2 import rref, particular_solution, nullspace
from lfsr_breaker.cipher import xor_bytes
from lfsr_breaker.paths import ENCRYPTED_FILE, ORIGINAL_PDF
from time import perf_counter

import numpy as np


rng = np.random.default_rng(42)
PDF_KEYWORDS = [
    # Object structure
    b"endobj",
    b"endstream",

    # Document structure
    b"/Type",
    b"/Catalog",
    b"/Pages",
    b"/Kids",
    b"/Count",
    b"/Parent",
    b"/Contents",
    b"/Resources",

    # Page properties
    b"/MediaBox",
    b"/CropBox",
    b"/Rotate",

    # Stream properties
    b"/Length",
    b"/Filter",
    b"/FlateDecode",
    b"/DecodeParms",

    # Fonts and images
    b"/Font",
    b"/BaseFont",
    b"/Subtype",
    b"/Encoding",
    b"/XObject",
    b"/ColorSpace",
    b"/BitsPerComponent",
    b"/Width",
    b"/Height",

    # Metadata
    b"/Creator",
    b"/Producer",
    b"/CreationDate",
    b"/ModDate",

    # File structure
    b"/Root",
    b"/Info",
    b"/Size",
    b"startxref",
    b"%%EOF"
]


def score_plaintext(plaintext):
    return sum(word in plaintext for word in PDF_KEYWORDS)


def generate_candidates(particular, basis):

    d = basis.shape[0]

    if d > 16:
        raise ValueError("Solution space too large")

    ids = rng.permutation(2**d)

    shifts = np.arange(d - 1, -1, -1)

    combinations = (
        (ids[:, None] >> shifts) & 1
    ).astype(np.uint8)

    candidates = (particular + combinations @ basis) % 2

    return candidates

def search_candidates(ciphertext, candidates, initial_state, threshold):

    start = perf_counter()

    for attempt, coefficients in enumerate(candidates, start=1):

        plaintext = xor_bytes(
            ciphertext,
            initial_state,
            coefficients
        )

        score = score_plaintext(plaintext)

        if score >= threshold:

            elapsed = perf_counter() - start

            return plaintext, score, attempt, elapsed

    elapsed = perf_counter() - start

    return None, None, len(candidates), elapsed


if __name__ == "__main__":

    n = 24

    ciphertext = ENCRYPTED_FILE.read_bytes()

    keystream = extract_keystream(ciphertext)

    A, b = build_system(keystream, L=n)

    M, pivot_cols, inconsistent = rref(A, b)

    if inconsistent:
        print("No solutions exist.")

    else:
        particular = particular_solution(M, pivot_cols)
        basis = nullspace(M, pivot_cols)

        candidates = generate_candidates(particular, basis)

        print("Register length:", n)
        print("Number of equations:", A.shape[0])
        print("Rank:", len(pivot_cols))
        print("Nullity:", basis.shape[0])
        print("Total candidates:", len(candidates))

        assert np.all(
            (A @ candidates.T) % 2 == b[:, None]
        )

        initial_state = keystream[:n]

        threshold = 3

        # Warm up Numba before measuring execution time
        xor_bytes(ciphertext[:1], initial_state, candidates[0])

        plaintext, score, attempts, elapsed = search_candidates(
            ciphertext,
            candidates,
            initial_state,
            threshold
        )

        print("Threshold:", threshold)
        print("Candidates tested:", attempts)
        print("Execution time:", elapsed)

        if plaintext is not None:

            original = ORIGINAL_PDF.read_bytes()

            correct = plaintext == original

            print("Accepted score:", score)
            print("Correct decryption:", correct)

        else:
            print("No candidate accepted.")