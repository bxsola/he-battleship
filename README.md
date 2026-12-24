# Two-player homomorphic Battleship

A console Battleship game in which each guess is checked against an **encrypted** board, using the Paillier cryptosystem from the [`phe`](https://python-paillier.readthedocs.io/) library. The assignment brief is in [ASSIGNMENT.md](ASSIGNMENT.md).

## Install and run

You need Python 3.10 or newer.

Windows PowerShell:

```powershell
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
.venv\Scripts\python game.py
```

macOS or Linux:

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python game.py
```

Add `--demo` to watch two automatic players. To run the tests, use the same Python with `-m unittest discover -s tests`.

Setup generates two 3072-bit keypairs and encrypts 200 cells, which takes several seconds. `gmpy2` is included because `phe` uses it automatically and is much slower without it.

## Rules

- Each player has a 10×10 board with ships of length 5, 4, 3, 2 and 2 (16 cells). Ships are straight, in bounds and do not overlap. They may touch.
- Guesses run from `A1` to `J10`. Turns alternate after both hits and misses.
- A guess reveals only HIT or MISS. The game does not announce sunk ships.
- Invalid and repeated guesses are rejected and do not use up the turn.
- The first player to hit all 16 cells wins immediately.

## Design

| File | Purpose |
| --- | --- |
| `board.py` | Coordinates, ships and placement rules |
| `protocol.py` | Encryption, homomorphic evaluation and decryption |
| `engine.py` | Turns, recorded hits and misses, and the winner |
| `game.py` | Console interface and demo |

## Protocol

The protocol runs once in each direction. When Alice guesses at Bob's board:

1. **Keys.** Alice generates a Paillier keypair. She keeps the secret key and shares the public key with Bob and the evaluator.
2. **Setup.** Bob encodes his board as 100 values (1 for ship, 0 for water). He encrypts each one separately under Alice's public key and sends the ciphertexts **only to the evaluator**.
3. **Guess.** Alice sends a coordinate to the evaluator, which selects that cell's ciphertext, `Enc(b)`.
4. **Evaluation.** Without decrypting anything, the evaluator computes `Enc(r · (b − 1))` for a fresh random unit `r`, then re-randomizes it.
5. **Result.** Alice decrypts that single answer. Zero means HIT and anything else means MISS. She announces only that word.

For Bob's guesses the roles swap, using Bob's own keypair and Alice's board.

### Homomorphic operations

| Step | On ciphertexts (mod N²) | Effect on plaintext (mod N) |
| --- | --- | --- |
| Subtract 1 | `Enc(b) × Enc(−1)` | `b − 1`: 0 for ship, −1 for water |
| Blind | `Enc(d) ^ r` | `r × d` |
| Re-randomize | `× Enc(0)` | unchanged |

Paillier supports adding plaintexts and multiplying them by a known number, which is all this needs. A hit always decrypts to 0. A miss decrypts to `−r`, which is uniformly random among the units modulo N, so it carries no information beyond "not zero". The code uses the library's raw integer interface because the blinded values cover the whole range modulo N, which the standard signed encoding does not allow.

### Who holds and sees what

| | Alice (guessing) | Bob (defending) | Evaluator |
| --- | --- | --- | --- |
| Alice's secret key | Holds | Never | Never |
| Alice's public key | Yes | Yes | Yes |
| Bob's plaintext board | Never | Yes | Never |
| Bob's encrypted board | **Never** | Creates it | Holds |
| Blinding value `r` | Never | Never | Creates and discards it |
| Blinded answer | Decrypts it | No | Creates it |
| Guess and HIT or MISS | Yes | Yes | Yes, both are public |

## Trust assumptions

- All parties are **honest but curious**: they follow the protocol but may study everything they receive.
- The evaluator is trusted to follow the protocol and **must not collude with the guesser**. The guesser's key would decrypt the whole encrypted board.
- The guesser is trusted to announce the decrypted result honestly.
- Paillier's security relies on the decisional composite residuosity assumption. The game uses 3072-bit keys. The tests use 512-bit keys for speed only, and those are not secure.

## Limitations

- **This is a local simulation, not a secure boundary.** Both players and both evaluators run in one Python process. Anyone who can inspect its memory or change the code can read the keys and boards. The separation is in the code structure. A real deployment would run each role on a separate machine with authenticated connections.
- There is no protection against cheating. The defender does not prove that the encrypted board is a legal fleet, and the evaluator does not prove that its answer is correct.
- Players share one screen. The game clears it after ship placement, but some terminals may keep earlier output.
- Python cannot reliably erase secrets from memory.
- Guesses are not hidden from the opponent or the evaluator.
- Hits gradually reveal ship positions, as in normal Battleship.

## Tests

| File | Covers |
| --- | --- |
| `tests/test_board.py` | Valid and invalid fleets, and coordinates |
| `tests/test_protocol.py` | Encrypted results compared with plaintext for all 100 cells, blinding, and what the evaluator holds |
| `tests/test_engine.py` | Hits, misses, repeated and out-of-bounds guesses, turn order, and winning on the 16th hit |
| `tests/test_console.py` | Complete scripted and automatic games, and manual placement |

## Example game

This is an excerpt from [TRANSCRIPT.txt](TRANSCRIPT.txt), the unedited output of a full `--demo` game:

```text
Turn 1: Alice guesses B2: MISS (0/16 hits)
Turn 2: Bob guesses A2: MISS (0/16 hits)
Turn 3: Alice guesses A6: MISS (0/16 hits)
Turn 4: Bob guesses E9: MISS (0/16 hits)
Turn 5: Alice guesses J9: MISS (0/16 hits)
Turn 6: Bob guesses I5: MISS (0/16 hits)
...
Turn 107: Alice guesses A9: MISS (14/16 hits)
Turn 108: Bob guesses J4: MISS (15/16 hits)
Turn 109: Alice guesses J7: MISS (14/16 hits)
Turn 110: Bob guesses J1: HIT (16/16 hits)

Bob wins!
Alice: 14 hits, 41 misses
Bob: 16 hits, 39 misses
```
