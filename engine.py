"""Turn order, guess tracking and the winning condition."""

from __future__ import annotations

from dataclasses import dataclass

from board import FLEET_CELLS, Board, Cell, validate_cell
from protocol import KEY_BITS, Evaluator, Guesser, encrypt_board


class GameOver(Exception):
    """Raised when someone guesses after the game has been won."""


@dataclass(frozen=True)
class TurnResult:
    """Everything a turn makes public."""

    player: int
    cell: Cell
    hit: bool
    won: bool


class Game:
    """A two-player game. Players are numbered 0 and 1, and 0 goes first.

    The plaintext boards are used only to create ciphertexts during setup.
    The Game does not keep them, so every result comes from the protocol.
    """

    def __init__(self, boards: tuple[Board, Board], key_bits: int = KEY_BITS):
        if len(boards) != 2:
            raise ValueError("The game needs exactly two boards.")
        self._guessers = (Guesser(key_bits), Guesser(key_bits))
        # _evaluators[p] answers player p's guesses about the opponent's board,
        # which is encrypted under player p's public key.
        self._evaluators = tuple(
            Evaluator(
                self._guessers[p].public_key,
                encrypt_board(self._guessers[p].public_key, boards[1 - p]),
            )
            for p in (0, 1)
        )
        self._hits: tuple[set[Cell], set[Cell]] = (set(), set())
        self._misses: tuple[set[Cell], set[Cell]] = (set(), set())
        self.current = 0
        self.winner: int | None = None

    def hits(self, player: int) -> frozenset[Cell]:
        return frozenset(self._hits[player])

    def misses(self, player: int) -> frozenset[Cell]:
        return frozenset(self._misses[player])

    def guess(self, cell: Cell) -> TurnResult:
        """Play the current player's turn. A rejected guess changes nothing."""
        if self.winner is not None:
            raise GameOver("The game is already over.")
        validate_cell(cell)
        player = self.current
        if cell in self._hits[player] or cell in self._misses[player]:
            raise ValueError("You have already guessed that coordinate.")

        response = self._evaluators[player].evaluate(cell)
        hit = self._guessers[player].is_hit(response)

        (self._hits if hit else self._misses)[player].add(cell)
        if len(self._hits[player]) == FLEET_CELLS:
            self.winner = player
        else:
            self.current = 1 - player
        return TurnResult(player, cell, hit, self.winner == player)
