"""Encrypted hit testing with the Paillier cryptosystem (via `phe`).

For each direction of play there are three roles:

  guesser    holds the keypair; decrypts one blinded answer per guess
  defender   encrypts their board under the guesser's PUBLIC key
  evaluator  holds the encrypted board and the public key, never a secret key

The encrypted board must never be given to the guesser, who could decrypt it.
"""

from __future__ import annotations

from math import gcd
from secrets import randbelow

from phe import paillier
from phe.util import powmod

from board import BOARD_SIZE, Board, Cell, cell_index

KEY_BITS = 3072


def random_unit(n: int) -> int:
    """Uniformly sample from the invertible residues modulo n."""
    while True:
        r = randbelow(n - 1) + 1
        if gcd(r, n) == 1:
            return r


def encrypt_residue(public_key, m: int) -> int:
    """Encrypt m modulo N with fresh randomness."""
    return public_key.raw_encrypt(m % public_key.n, r_value=random_unit(public_key.n))


def encrypt_board(public_key, board: Board) -> list[int]:
    """Defender: encrypt all 100 cells separately, so none can be compared."""
    return [encrypt_residue(public_key, bit) for bit in board.as_bits()]


class Evaluator:
    """Answers guesses about one encrypted board without any secret key."""

    def __init__(self, public_key, encrypted_board: list[int]):
        if len(encrypted_board) != BOARD_SIZE**2:
            raise ValueError("An encrypted board must have 100 cells.")
        self._public_key = public_key
        self._encrypted_board = tuple(encrypted_board)

    def evaluate(self, guess: Cell) -> int:
        """Return a blinded encryption of zero for a hit, or of noise for a miss."""
        pk = self._public_key
        encrypted_cell = self._encrypted_board[cell_index(guess)]

        # Homomorphic addition: Enc(cell) * Enc(-1) = Enc(cell - 1).
        # The plaintext is now 0 for a ship and -1 for water.
        difference = encrypted_cell * encrypt_residue(pk, -1) % pk.nsquare

        # Homomorphic scalar multiplication: Enc(d) ^ r = Enc(r * d).
        # Zero stays zero; -1 becomes a uniformly random unit.
        blinded = powmod(difference, random_unit(pk.n), pk.nsquare)

        # Homomorphic addition of zero: gives the answer fresh randomness.
        return blinded * encrypt_residue(pk, 0) % pk.nsquare


class Guesser:
    """Holds one player's keypair. Only the public key is ever handed out."""

    def __init__(self, key_bits: int = KEY_BITS):
        self.public_key, self._private_key = paillier.generate_paillier_keypair(
            n_length=key_bits
        )

    def is_hit(self, response: int) -> bool:
        """Decrypt one blinded answer and keep only whether it is zero."""
        return self._private_key.raw_decrypt(response) == 0
