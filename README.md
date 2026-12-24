# Homomorphic Encryption: Battleship starter (2026)

This is a **one-ship, 1×11 teaching demo**, not the full homework solution.

## Run

Use Python 3.10+ and [uv](https://docs.astral.sh/uv/):

```sh
uv sync
uv run game.py
uv run python -m unittest discover -s tests
```

Or install `phe==1.5.0` in a virtual environment and run `python game.py`.
Key generation and encrypted operations may take a few seconds.

## Protocol and threat model

1. Bob creates a Paillier keypair and sends only the public key to Alice and the evaluator.
2. Alice chooses her secret index m (0–10) and sends Enc(m) to the evaluator, never to Bob.
3. For each valid public guess g, the evaluator subtracts g homomorphically, raises the ciphertext to a fresh uniformly sampled unit r modulo N, and independently re-randomizes with Enc(0).
4. Bob decrypts the response using raw modular decoding. Zero means hit; a nonzero unit means miss. The program prints only that outcome.

If m ≠ g, the difference is a unit modulo N because the two large primes exceed the maximum absolute difference (10). Multiplication by a uniformly random unit therefore makes a miss uniformly distributed over the units, while a hit stays zero. The raw interface avoids the signed encoding limits of the standard `phe` interface.

This is an **honest-but-curious, non-colluding role simulation**. The evaluator sees guesses; Alice knows her own ship. Bob receives only blinded responses. Bob must never receive the encrypted secret directly, since he holds its key. All roles run in one Python process for demonstration, so inspecting process memory or modifying the program bypasses the separation. There is no malicious-party security, authenticated transport, or proof of valid ship placement. Unrestricted guesses eventually reveal the position as intended by the game.

The previous demo printed the secret and masked distance, used non-cryptographic random masking, allowed out-of-range/repeated guesses, and did not justify the signed-value masking claim. This version addresses those classroom issues and intentionally retains only the one-ship setup.

For the full project, see **ASSIGNMENT.md**. The assignment may use a different key-ownership model as long as students document who can decrypt what.

Reference: [python-paillier documentation](https://python-paillier.readthedocs.io/en/latest/usage.html).
