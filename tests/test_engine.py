import unittest

from board import FLEET, Board, Ship
from engine import Game, GameOver

TEST_KEY_BITS = 512  # Tiny keys for tests ONLY. The game uses 3072 bits.
# Player 0's ships are horizontal and player 1's are vertical, so a mix-up
# between the two boards would change the results.
HORIZONTAL = Board([Ship((i * 2, 0), n, True) for i, n in enumerate(FLEET)])
VERTICAL = Board([Ship((0, i * 2), n, False) for i, n in enumerate(FLEET)])
ALL_CELLS = [(r, c) for r in range(10) for c in range(10)]


class EngineTests(unittest.TestCase):
    def setUp(self):
        self.game = Game((HORIZONTAL, VERTICAL), key_bits=TEST_KEY_BITS)

    def test_guesses_hit_the_opponents_board(self):
        # (1, 0) is a ship only on VERTICAL; (0, 1) only on HORIZONTAL.
        self.assertTrue(self.game.guess((1, 0)).hit)
        self.assertFalse(self.game.guess((1, 0)).hit)
        self.assertFalse(self.game.guess((0, 1)).hit)
        self.assertTrue(self.game.guess((0, 1)).hit)
        self.assertEqual(self.game.hits(0), {(1, 0)})
        self.assertEqual(self.game.misses(0), {(0, 1)})
        self.assertEqual(self.game.hits(1), {(0, 1)})
        self.assertEqual(self.game.misses(1), {(1, 0)})

    def test_turns_alternate_after_hits_and_misses(self):
        players = [self.game.guess(c).player for c in ((0, 0), (0, 0), (9, 9), (9, 9))]
        self.assertEqual(players, [0, 1, 0, 1])

    def test_repeated_guess_keeps_the_turn(self):
        for cell in ((0, 0), (9, 9)):  # A hit, then a miss.
            self.game.guess(cell)
            self.game.guess(cell)  # The opponent may guess the same coordinate.
            with self.assertRaises(ValueError):
                self.game.guess(cell)
            self.assertEqual(self.game.current, 0)
        self.assertEqual(len(self.game.hits(0)), 1)
        self.assertEqual(len(self.game.misses(0)), 1)

    def test_out_of_bounds_guess_keeps_the_turn(self):
        for bad in ((-1, 0), (0, -1), (10, 0), (0, 10), ("A", 1), None):
            with self.subTest(guess=bad), self.assertRaises(ValueError):
                self.game.guess(bad)
        self.assertEqual(self.game.current, 0)
        self.assertFalse(self.game.hits(0) | self.game.misses(0))

    def play_until_won(self, winner, winner_cells, loser_cells):
        cells = {winner: iter(winner_cells), 1 - winner: iter(loser_cells)}
        while self.game.winner is None:
            result = self.game.guess(next(cells[self.game.current]))
            self.assertEqual(result.won, len(self.game.hits(result.player)) == 16)
        return result

    def test_either_player_wins_on_exactly_the_16th_hit(self):
        for winner, target, own in ((0, VERTICAL, HORIZONTAL), (1, HORIZONTAL, VERTICAL)):
            with self.subTest(winner=winner):
                self.game = Game((HORIZONTAL, VERTICAL), key_bits=TEST_KEY_BITS)
                ships = [c for c in ALL_CELLS if target.is_ship(c)]
                water = [c for c in ALL_CELLS if not own.is_ship(c)]
                result = self.play_until_won(winner, ships, water)
                self.assertEqual((result.player, result.hit, result.won), (winner, True, True))
                self.assertEqual(self.game.winner, winner)
                self.assertEqual(len(self.game.hits(winner)), 16)
                # Player 0 moves first, so the loser has 15 turns or 16.
                self.assertEqual(len(self.game.misses(1 - winner)), 15 + winner)
                with self.assertRaises(GameOver):
                    self.game.guess((9, 9))

    def test_game_does_not_keep_plaintext_boards(self):
        self.assertFalse(any(isinstance(v, Board) for v in vars(self.game).values()))


if __name__ == "__main__":
    unittest.main()
