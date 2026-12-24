import unittest
from math import gcd

from phe import paillier

from board import random_board
from protocol import Evaluator, Guesser, encrypt_board, random_unit

TEST_KEY_BITS = 512  # Tiny keys for tests ONLY. The game uses 3072 bits.


class ProtocolTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.guesser = Guesser(TEST_KEY_BITS)
        cls.board = random_board()
        cls.ciphertexts = encrypt_board(cls.guesser.public_key, cls.board)
        cls.evaluator = Evaluator(cls.guesser.public_key, cls.ciphertexts)

    def test_encrypted_result_matches_plaintext_for_every_cell(self):
        for row in range(10):
            for col in range(10):
                with self.subTest(row=row, col=col):
                    response = self.evaluator.evaluate((row, col))
                    self.assertEqual(
                        self.guesser.is_hit(response), self.board.is_ship((row, col))
                    )

    def test_decrypted_answers_reveal_only_hit_or_miss(self):
        cells = [(r, c) for r in range(10) for c in range(10)]
        n = self.guesser.public_key.n
        misses = []
        for cell in cells:
            value = self.guesser._private_key.raw_decrypt(self.evaluator.evaluate(cell))
            if self.board.is_ship(cell):
                self.assertEqual(value, 0)
            else:
                self.assertEqual(gcd(value, n), 1)
                self.assertNotIn(value, (1, n - 1))
                misses.append(value)
        self.assertEqual(len(set(misses)), len(misses))

    def test_ciphertexts_are_randomized(self):
        # Equal cells must not look equal, on the board or in repeated answers.
        self.assertEqual(len(set(self.ciphertexts)), 100)
        self.assertNotEqual(
            self.evaluator.evaluate((0, 0)), self.evaluator.evaluate((0, 0))
        )

    def test_evaluator_holds_no_secret_key_or_plaintext_board(self):
        held = vars(self.evaluator)
        self.assertEqual(set(held), {"_public_key", "_encrypted_board"})
        self.assertIsInstance(held["_public_key"], paillier.PaillierPublicKey)
        self.assertFalse(set(held["_encrypted_board"]) & {0, 1})

    def test_evaluator_rejects_bad_input(self):
        for bad in ((-1, 0), (0, 10), ("0", 0), (True, 0), (0,), 5):
            with self.subTest(guess=bad), self.assertRaises(ValueError):
                self.evaluator.evaluate(bad)
        with self.assertRaises(ValueError):
            Evaluator(self.guesser.public_key, self.ciphertexts[:-1])

    def test_unit_sampler(self):
        for _ in range(100):
            r = random_unit(35)
            self.assertTrue(0 < r < 35 and gcd(r, 35) == 1)


if __name__ == "__main__":
    unittest.main()
