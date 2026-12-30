# Contributing

Bastionary is free and open source. Issues and pull requests are welcome on the project's Git forge.

- Install the dev tools with `pip install -r requirements.txt -r requirements-dev.txt`.
- Run `ruff check .` and `pytest tests -q` before opening a pull request. The suite includes a lint gate (`tests/auto/test_ruff_clean.py`), so any ruff finding fails it.
- Keep changes small and focused; add or update a test with each behavior change.
- Do not add billing, payment-processor or hosted-service code to this repository.
- Report security problems privately, as described in [SECURITY.md](SECURITY.md).
