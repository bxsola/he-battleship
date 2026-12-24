"""Console interface for two-player homomorphic Battleship.

  python game.py          two people sharing one keyboard
  python game.py --demo   two automatic players (used for the transcript)

Both players run in this one process, so this is NOT a secure boundary.
See README.md for the privacy model.
"""

from __future__ import annotations

import argparse
import os
import sys
from secrets import choice

from board import (
    BOARD_SIZE,
    FLEET,
    FLEET_CELLS,
    ROWS,
    Board,
    Cell,
    Ship,
    check_ship,
    format_cell,
    parse_cell,
    random_board,
)
from engine import Game
from protocol import KEY_BITS


def clear_screen() -> None:
    """Hide the previous player's private screen, including scrollback."""
    if sys.stdout.isatty():
        os.system("cls" if os.name == "nt" else "clear")
        print("\033[3J", end="", flush=True)


def draw_grid(symbols: dict[Cell, str]) -> str:
    lines = ["   " + " ".join(str(col + 1) for col in range(BOARD_SIZE))]
    for row in range(BOARD_SIZE):
        cells = (symbols.get((row, col), ".") for col in range(BOARD_SIZE))
        lines.append(f"{ROWS[row]}  " + " ".join(cells))
    return "\n".join(lines)


def draw_board(board: Board) -> str:
    """The owner's private view of their own fleet."""
    every_cell = ((r, c) for r in range(BOARD_SIZE) for c in range(BOARD_SIZE))
    return draw_grid({cell: "S" for cell in every_cell if board.is_ship(cell)})


def draw_tracking(game: Game, player: int) -> str:
    """Public results of a player's own guesses."""
    symbols = {cell: "X" for cell in game.hits(player)}
    symbols.update({cell: "o" for cell in game.misses(player)})
    return draw_grid(symbols)


def place_manually() -> Board:
    ships: list[Ship] = []
    occupied: set[Cell] = set()
    for length in FLEET:
        while True:
            print("\n" + draw_grid({cell: "S" for cell in occupied}))
            entry = input(f"Ship of length {length} (such as B7 H or B7 V): ").split()
            try:
                if len(entry) != 2 or entry[1].upper() not in ("H", "V"):
                    raise ValueError("Enter a coordinate, a space, then H or V.")
                ship = Ship(parse_cell(entry[0]), length, entry[1].upper() == "H")
                occupied |= check_ship(ship, occupied)
            except ValueError as exc:
                print(f"Invalid placement: {exc}")
                continue
            ships.append(ship)
            break
    return Board(ships)


def set_up_player(name: str, other: str) -> Board:
    clear_screen()
    input(f"{name}, make sure {other} is not looking, then press Enter.")
    while True:
        answer = input("Place ships (r)andomly or (m)anually? ").strip().lower()
        if answer in ("r", "m"):
            break
        print("Enter r or m.")
    board = random_board() if answer == "r" else place_manually()
    print(f"\n{name}'s secret fleet:\n{draw_board(board)}")
    input("Press Enter to hide it.")
    clear_screen()
    return board


def ask_name(number: int, taken: str | None = None) -> str:
    while True:
        name = input(f"Player {number} name: ").strip()
        if name and name != taken:
            return name
        print("Enter a name that is not blank or already used.")


def pick_demo_guess(game: Game) -> Cell:
    """Guess beside a known hit where possible, using public results only."""
    player = game.current
    hits = game.hits(player)
    tried = hits | game.misses(player)
    every_cell = [(r, c) for r in range(BOARD_SIZE) for c in range(BOARD_SIZE)]
    untried = [cell for cell in every_cell if cell not in tried]
    beside_hit = [
        (r, c)
        for r, c in untried
        if hits & {(r - 1, c), (r + 1, c), (r, c - 1), (r, c + 1)}
    ]
    return choice(beside_hit or untried)


def play(game: Game, names: tuple[str, str], demo: bool) -> None:
    turn = 1
    while game.winner is None:
        player = game.current
        if demo:
            cell = pick_demo_guess(game)
        else:
            print(f"\n{names[player]}'s guesses so far (X hit, o miss):")
            print(draw_tracking(game, player))
        while True:
            try:
                if not demo:
                    cell = parse_cell(input(f"{names[player]}'s guess: "))
                result = game.guess(cell)
                break
            except ValueError as exc:
                print(f"Invalid guess: {exc} It is still your turn.")
        outcome = "HIT" if result.hit else "MISS"
        score = f"{len(game.hits(player))}/{FLEET_CELLS} hits"
        print(f"Turn {turn}: {names[player]} guesses {format_cell(cell)}: {outcome} ({score})")
        turn += 1
    print(f"\n{names[game.winner]} wins!")
    for player in (0, 1):
        hits, misses = len(game.hits(player)), len(game.misses(player))
        print(f"{names[player]}: {hits} hits, {misses} misses")


def main() -> None:
    parser = argparse.ArgumentParser(description="Two-player homomorphic Battleship")
    parser.add_argument("--demo", action="store_true", help="watch two automatic players")
    demo = parser.parse_args().demo

    print("HOMOMORPHIC BATTLESHIP")
    print("Local simulation: both players share one process, so this is not secure isolation.")
    if demo:
        names = ("Alice", "Bob")
        boards = (random_board(), random_board())
    else:
        first = ask_name(1)
        names = (first, ask_name(2, taken=first))
        boards = (set_up_player(*names), set_up_player(*reversed(names)))
    print(f"Generating {KEY_BITS}-bit keys and encrypting both boards...")
    game = Game(boards)
    del boards  # For clarity only; not secure memory erasure.
    print(f"Ready. {names[0]} goes first.\n")
    play(game, names, demo)


if __name__ == "__main__":
    try:
        main()
    except (KeyboardInterrupt, EOFError):
        print("\nGame exited.")
