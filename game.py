"""One-ship Paillier equality demo. This is NOT a network-secure game.

Alice has a secret index. Bob holds the decryption key. An evaluator sees the
encrypted index and Bob's public guess, but never the secret key. It returns
only a freshly randomized, blinded encryption of the difference.
"""

from __future__ import annotations

from math import gcd
from secrets import randbelow

from phe import paillier

BOARD_SIZE = 11
KEY_BITS = 3072


def validate_index(index: int) -> None:
    if type(index) is not int or not 0 <= index < BOARD_SIZE:
        raise ValueError(f"Index must be an integer from 0 to {BOARD_SIZE - 1}.")


def random_unit(n: int) -> int:
    """Uniformly sample from the invertible residues modulo n."""
    while True:
        r = randbelow(n - 1) + 1
        if gcd(r, n) == 1:
            return r


def encrypt_residue(public_key, m: int) -> int:
    """Raw encoding intentionally works over the entire plaintext ring."""
    return public_key.raw_encrypt(m % public_key.n, r_value=random_unit(public_key.n))


def alice_encrypt_ship(public_key, ship: int) -> int:
    validate_index(ship)
    return encrypt_residue(public_key, ship)


class Evaluator:
    """Public-key-only role. In a real protocol, run in an isolated service."""

    def __init__(self, public_key, encrypted_ship: int):
        self.public_key = public_key
        self._encrypted_ship = encrypted_ship
        self._guesses: set[int] = set()

    def evaluate(self, guess: int) -> int:
        validate_index(guess)
        if guess in self._guesses:
            raise ValueError("You have already guessed that index.")
        pk = self.public_key

        # Paillier ciphertext multiplication adds plaintexts:
        # Enc(m) * Enc(-guess) = Enc(m - guess) mod N^2.
        difference = self._encrypted_ship * encrypt_residue(pk, -guess) % pk.nsquare

        # Exponentiation multiplies the plaintext by a public-to-evaluator scalar.
        # Keep r secret from Bob. A unit maps units to units and preserves zero.
        r = random_unit(pk.n)
        blinded = pow(difference, r, pk.nsquare)

        # Re-randomize independently before returning the ciphertext.
        response = blinded * encrypt_residue(pk, 0) % pk.nsquare
        self._guesses.add(guess)
        return response


def bob_is_hit(private_key, response: int) -> bool:
    """Decrypt a raw residue, then disclose only whether it equals zero."""
    return private_key.raw_decrypt(response) == 0


def main() -> None:
    print("HOMOMORPHIC BATTLESHIP — one-ship demonstration")
    print("Simulated roles in one process; no real network isolation.")
    print("Bob is generating a Paillier keypair...")
    pk, sk = paillier.generate_paillier_keypair(n_length=KEY_BITS)

    # Alice knows her randomly chosen position. It is never printed.
    ship = randbelow(BOARD_SIZE)
    evaluator = Evaluator(pk, alice_encrypt_ship(pk, ship))
    del ship  # For clarity only; not secure memory erasure.
    print("Alice has encrypted her ship. Guess an index from 0 to 10.")
    attempts = 0
    while attempts < BOARD_SIZE:
        try:
            guess = int(input("Bob's guess: "))
            response = evaluator.evaluate(guess)
        except ValueError as exc:
            print(f"Invalid move: {exc}")
            continue
        attempts += 1
        if bob_is_hit(sk, response):
            print(f"HIT! Found the ship after {attempts} valid guess(es).")
            return
        print("MISS")
    raise RuntimeError("All positions tried without a hit; protocol error.")


if __name__ == "__main__":
    try:
        main()
    except (KeyboardInterrupt, EOFError):
        print("\nGame exited.")
