
from pathlib import Path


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
    lfsr = LFSR(state, coefficients)

    data = Path(input_file).read_bytes()

    result = bytes(
        byte ^ lfsr.generate_byte()
        for byte in data
    )

    Path(output_file).write_bytes(result)

    print(f"Output: {output_file}")
    print(f"Processed: {len(data)} bytes")


if __name__ == "__main__":

    state = [1, 0, 0, 1, 1, 0, 1, 0]

    coefficients = [1, 0, 1, 1, 1, 0, 0, 0]

    cipher(
        "original.pdf",
        "encrypted.bin",
        state,
        coefficients
    )

    cipher(
        "encrypted.bin",
        "decrypted.pdf",
        state,
        coefficients
    )

    assert (
        Path("original.pdf").read_bytes()
        == Path("decrypted.pdf").read_bytes()
    )

    print("Decryption verified successfully.")
