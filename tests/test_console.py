import io
import unittest
from contextlib import redirect_stdout
from unittest.mock import patch

import game as console
from board import Board, format_cell
from engine import Game
from test_engine import ALL_CELLS, HORIZONTAL, TEST_KEY_BITS, VERTICAL


class ConsoleTests(unittest.TestCase):
    def test_full_scripted_game(self):
        ships = [format_cell(c) for c in ALL_CELLS if VERTICAL.is_ship(c)]
        water = [format_cell(c) for c in ALL_CELLS if not HORIZONTAL.is_ship(c)]
        entries = ["Z9"]  # Rejected, and still the first player's turn.
        for ship, miss in zip(ships, water):
            entries += [ship, miss]
        entries.insert(3, ships[0])  # Repeat, also rejected.
        output = io.StringIO()
        game = Game((HORIZONTAL, VERTICAL), key_bits=TEST_KEY_BITS)
        with patch("builtins.input", side_effect=entries), redirect_stdout(output):
            console.play(game, ("Ann", "Ben"), demo=False)
        text = output.getvalue()
        self.assertEqual(text.count("Invalid guess"), 2)
        self.assertIn("Turn 1: Ann guesses A1: HIT (1/16 hits)", text)
        self.assertIn("Turn 31: Ann", text)
        self.assertIn("Ann wins!", text)
        # Shared output never contains keys, ciphertexts or masks.
        self.assertNotRegex(text, r"\d{5,}")

    def test_manual_placement_retries_bad_entries(self):
        entries = [
            "A1", "A7 H", "A1 X",  # Rejected: no direction, off board, bad direction.
            "A1 H", "A1 V",  # The second overlaps the first.
            "B1 H", "C1 H", "D1 H", "E1 H",
        ]
        output = io.StringIO()
        with patch("builtins.input", side_effect=entries), redirect_stdout(output):
            board = console.place_manually()
        self.assertIsInstance(board, Board)
        self.assertEqual(output.getvalue().count("Invalid placement"), 4)
        self.assertEqual(sum(board.as_bits()), 16)

    def test_demo_plays_to_a_winner(self):
        game = Game((HORIZONTAL, VERTICAL), key_bits=TEST_KEY_BITS)
        with redirect_stdout(io.StringIO()):
            console.play(game, ("Alice", "Bob"), demo=True)
        self.assertEqual(len(game.hits(game.winner)), 16)


if __name__ == "__main__":
    unittest.main()
