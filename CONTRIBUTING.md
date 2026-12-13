# Contributing

Contributions are welcome, particularly real integration examples, isolation
tests, adversarial protocol tests, and reproducibility improvements.

1. Fork the repository and create a branch.
2. Use Python 3.9 or newer and keep runtime dependencies minimal.
3. Add tests for changed behavior and run:

   ```sh
   python3 -B -m unittest discover -s tests -v
   python3 -B -m examples.demo
   python3 -B -m examples.gateway_demo
   ```

4. Open a pull request describing the problem, change, tests, and any change
   to assumptions or limitations.

Use synthetic or appropriately licensed public examples. Never include private
datasets, API keys, signing keys, evaluation labels or proprietary code in
issues or pull requests. Report security concerns as described in SECURITY.md.
