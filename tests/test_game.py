import unittest
from math import gcd

from phe import paillier
from game import BOARD_SIZE, Evaluator, alice_encrypt_ship, bob_is_hit, random_unit


class DemoTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        # Tiny keys for tests ONLY. The normal demo generates 3072-bit keys.
        cls.pk, cls.sk = paillier.generate_paillier_keypair(n_length=512)

    def test_every_ship_and_guess(self):
        for ship in range(BOARD_SIZE):
            evaluator = Evaluator(self.pk, alice_encrypt_ship(self.pk, ship))
            for guess in range(BOARD_SIZE):
                with self.subTest(ship=ship, guess=guess):
                    response = evaluator.evaluate(guess)
                    value = self.sk.raw_decrypt(response)
                    self.assertEqual(bob_is_hit(self.sk, response), ship == guess)
                    if ship != guess:
                        self.assertEqual(gcd(value, self.pk.n), 1)

    def test_invalid_and_repeated_guesses(self):
        evaluator = Evaluator(self.pk, alice_encrypt_ship(self.pk, 7))
        for bad in (-1, BOARD_SIZE, "1", True):
            with self.assertRaises(ValueError):
                evaluator.evaluate(bad)
        evaluator.evaluate(1)
        with self.assertRaises(ValueError):
            evaluator.evaluate(1)

    def test_unit_sampler(self):
        for _ in range(100):
            r = random_unit(35)
            self.assertTrue(0 < r < 35 and gcd(r, 35) == 1)


if __name__ == "__main__":
    unittest.main()
