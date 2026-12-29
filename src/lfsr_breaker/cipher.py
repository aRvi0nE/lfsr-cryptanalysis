from pathlib import Path
from numba import njit
from time import perf_counter

import numpy as np

from lfsr_breaker.paths import ORIGINAL_PDF, ENCRYPTED_FILE, DECRYPTED_PDF


class LFSR:
    def __init__(self, state, coefficients):
        self.state = list(state)
        self.coefficients = list(coefficients)

        if len(self.state) != len(self.coefficients):
            raise ValueError("State and coefficients must have equal lengths")

        if not self.state or not any(self.state):
            raise ValueError("Initial state cannot be zero or empty")

        if any(b not in (0, 1) for b in self.state + self.coefficients):
            raise ValueError("Only binary values are allowed")

    def clock(self):
        output = self.state[0]

        feedback = sum(
            bit * coefficient
            for bit, coefficient in zip(
                self.state, self.coefficients
            )
        ) % 2

        self.state = self.state[1:] + [feedback]

        return output

    def generate_byte(self):
        value = 0

        for _ in range(8):
            value = (value << 1) | self.clock()

        return value


def cipher(input_file, output_file, state, coefficients):

    data = Path(input_file).read_bytes()

    start = perf_counter()

    result = xor_bytes(data, state, coefficients)

    elapsed = perf_counter() - start

    Path(output_file).write_bytes(result)

    print(f"Output: {output_file}")
    print(f"Processed: {len(data):,} bytes")
    print(f"Processing time: {elapsed:.3f}s")
    print(f"Throughput: {len(data) / elapsed / 1e6:.2f} MB/s")

@njit
def xor_kernel(data, state, coefficients, n):

    result = np.empty_like(data)

    for i in range(data.size):

        value = 0

        for _ in range(8):

            output = state & 1

            feedback = state & coefficients

            feedback ^= feedback >> 32
            feedback ^= feedback >> 16
            feedback ^= feedback >> 8
            feedback ^= feedback >> 4
            feedback ^= feedback >> 2
            feedback ^= feedback >> 1

            feedback &= 1

            state = (state >> 1) | (feedback << (n - 1))

            value = (value << 1) | output

        result[i] = data[i] ^ value

    return result


def xor_bytes(data, state, coefficients):

    lfsr = LFSR(state, coefficients)

    n = len(lfsr.state)

    if n > 63:
        raise ValueError("Maximum supported register length is 63")

    packed_state = sum(
        int(bit) << i
        for i, bit in enumerate(lfsr.state)
    )

    packed_coefficients = sum(
        int(bit) << i
        for i, bit in enumerate(lfsr.coefficients)
    )

    data = np.frombuffer(data, dtype=np.uint8)

    return xor_kernel(
        data,
        packed_state,
        packed_coefficients,
        n
    ).tobytes()


if __name__ == "__main__":

    state = [
        1, 0, 0, 1, 1, 0, 1, 0,
        1, 1, 0, 1, 0, 1, 0, 0,
        1, 1, 1, 0, 0, 1, 0, 1
    ]

    coefficients = [
        1, 0, 1, 1, 0, 0, 1, 0,
        0, 1, 1, 0, 1, 0, 0, 1,
        1, 0, 1, 0, 0, 1, 1, 0
    ]

    sample = ORIGINAL_PDF.read_bytes()[:256]

    reference = LFSR(state, coefficients)

    expected = bytes(
        byte ^ reference.generate_byte()
        for byte in sample
    )

    assert xor_bytes(sample, state, coefficients) == expected

    print("Optimised cipher matches original implementation.")

    cipher(
        ORIGINAL_PDF,
        ENCRYPTED_FILE,
        state,
        coefficients
    )

    cipher(
        ENCRYPTED_FILE,
        DECRYPTED_PDF,
        state,
        coefficients
    )

    assert (
        ORIGINAL_PDF.read_bytes()
        == DECRYPTED_PDF.read_bytes()
    )

    print("Decryption verified successfully.")
