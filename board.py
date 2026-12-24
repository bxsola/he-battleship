"""Plaintext boards: coordinates, ships and fleet placement rules.

A Board is private to the player who owns it. Nothing here does cryptography.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from secrets import SystemRandom

BOARD_SIZE = 10
FLEET = (5, 4, 3, 2, 2)
FLEET_CELLS = sum(FLEET)  # 16
ROWS = "ABCDEFGHIJ"

Cell = tuple[int, int]  # (row, column), both 0-9


def validate_cell(cell: Cell) -> None:
    ok = (
        isinstance(cell, tuple)
        and len(cell) == 2
        and all(type(v) is int and 0 <= v < BOARD_SIZE for v in cell)
    )
    if not ok:
        raise ValueError("Coordinate must be on the board, from A1 to J10.")


def cell_index(cell: Cell) -> int:
    """Position of a cell in a row-by-row list of all 100 cells."""
    validate_cell(cell)
    return cell[0] * BOARD_SIZE + cell[1]


def parse_cell(text: str) -> Cell:
    """Turn text such as 'B7' into a (row, column) pair."""
    match = re.fullmatch(r"([A-J])(10|[1-9])", text.strip().upper())
    if match is None:
        raise ValueError("Enter a row letter A-J and a column 1-10, such as B7.")
    return ROWS.index(match[1]), int(match[2]) - 1


def format_cell(cell: Cell) -> str:
    validate_cell(cell)
    return f"{ROWS[cell[0]]}{cell[1] + 1}"


@dataclass(frozen=True)
class Ship:
    """A straight ship, running right (horizontal) or down from `start`."""

    start: Cell
    length: int
    horizontal: bool

    def cells(self) -> list[Cell]:
        row, col = self.start
        if self.horizontal:
            return [(row, col + i) for i in range(self.length)]
        return [(row + i, col) for i in range(self.length)]


class Board:
    """One player's secret fleet. Construction fails unless it is complete."""

    def __init__(self, ships: list[Ship]):
        if sorted(ship.length for ship in ships) != sorted(FLEET):
            raise ValueError("A fleet needs exactly five ships: 5, 4, 3, 2 and 2.")
        occupied: set[Cell] = set()
        for ship in ships:
            occupied |= check_ship(ship, occupied)
        self._occupied = frozenset(occupied)

    def is_ship(self, cell: Cell) -> bool:
        validate_cell(cell)
        return cell in self._occupied

    def as_bits(self) -> list[int]:
        """All 100 cells, row by row: 1 for ship and 0 for water."""
        return [
            int((row, col) in self._occupied)
            for row in range(BOARD_SIZE)
            for col in range(BOARD_SIZE)
        ]


def check_ship(ship: Ship, occupied: set[Cell]) -> set[Cell]:
    """Return the ship's cells, or raise if it is out of bounds or overlaps."""
    cells = ship.cells()
    for cell in cells:
        try:
            validate_cell(cell)
        except ValueError:
            raise ValueError("That ship does not fit on the board.") from None
    if occupied.intersection(cells):
        raise ValueError("That ship overlaps another ship.")
    return set(cells)


def random_board() -> Board:
    """Place a legal fleet using the operating system's secure randomness."""
    rng = SystemRandom()
    ships: list[Ship] = []
    occupied: set[Cell] = set()
    for length in FLEET:
        while True:
            start = (rng.randrange(BOARD_SIZE), rng.randrange(BOARD_SIZE))
            ship = Ship(start, length, rng.choice((True, False)))
            try:
                occupied |= check_ship(ship, occupied)
            except ValueError:
                continue
            ships.append(ship)
            break
    return Board(ships)
