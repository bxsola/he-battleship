import unittest

from board import (
    FLEET,
    FLEET_CELLS,
    Board,
    Ship,
    format_cell,
    parse_cell,
    random_board,
)

# Rows A, C, E, G and I, all starting in column 1.
VALID_SHIPS = [Ship((row * 2, 0), length, True) for row, length in enumerate(FLEET)]


class FleetTests(unittest.TestCase):
    def test_valid_fleet_has_16_cells(self):
        bits = Board(VALID_SHIPS).as_bits()
        self.assertEqual(len(bits), 100)
        self.assertEqual(sum(bits), FLEET_CELLS)
        self.assertEqual(FLEET_CELLS, 16)

    def test_vertical_and_touching_ships_are_allowed(self):
        board = Board([Ship((0, col), length, False) for col, length in enumerate(FLEET)])
        self.assertTrue(board.is_ship((4, 0)))
        self.assertFalse(board.is_ship((5, 0)))
        self.assertTrue(board.is_ship((0, 1)))

    def test_ship_can_end_exactly_at_the_edge(self):
        Board([Ship((0, 5), 5, True)] + VALID_SHIPS[1:])
        Board([Ship((5, 9), 5, False)] + VALID_SHIPS[1:])

    def test_out_of_bounds_ships_are_rejected(self):
        for ship in (
            Ship((0, 6), 5, True),
            Ship((6, 9), 5, False),
            Ship((-1, 0), 5, False),
            Ship((0, -1), 5, True),
        ):
            with self.subTest(ship=ship), self.assertRaises(ValueError):
                Board([ship] + VALID_SHIPS[1:])

    def test_overlapping_ships_are_rejected(self):
        with self.assertRaises(ValueError):
            Board([Ship((0, 0), 5, False)] + VALID_SHIPS[1:])

    def test_wrong_fleets_are_rejected(self):
        for ships in (
            [],
            VALID_SHIPS[:-1],
            VALID_SHIPS + [Ship((9, 5), 2, True)],
            VALID_SHIPS[:-1] + [Ship((8, 0), 3, True)],
        ):
            with self.subTest(count=len(ships)), self.assertRaises(ValueError):
                Board(ships)

    def test_random_boards_are_valid(self):
        for _ in range(200):
            self.assertEqual(sum(random_board().as_bits()), FLEET_CELLS)


class CoordinateTests(unittest.TestCase):
    def test_every_coordinate_round_trips(self):
        for row in range(10):
            for col in range(10):
                self.assertEqual(parse_cell(format_cell((row, col))), (row, col))

    def test_lowercase_and_spaces_are_accepted(self):
        self.assertEqual(parse_cell(" j10 "), (9, 9))

    def test_bad_text_is_rejected(self):
        for text in ("", "A", "7", "A0", "A11", "K1", "A1B", "1A", "A-1", "A 1"):
            with self.subTest(text=text), self.assertRaises(ValueError):
                parse_cell(text)


if __name__ == "__main__":
    unittest.main()
