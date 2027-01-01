# Contributing

Bastionary is free and open source. Issues and pull requests are welcome on the project's Git forge.

## Getting started

Clone the repository, then create and activate a virtual environment:

```sh
python -m venv .venv
```

Install the development dependencies and pre-commit hooks:

```sh
pip install -r requirements.txt -r requirements-dev.txt
pip install pre-commit
pre-commit install
```

## Before you open a pull request

Run the checks below:

```sh
ruff check .
pytest tests -q
```

The test suite includes a lint gate, `tests/auto/test_ruff_clean.py`.

The browser tests in `tests/ui` open every hosted page in a headless browser. They check that no page throws when the server fails, refuses or cannot be reached, that destructive actions ask first, and that an administrator can sign in and open the admin pages. CI skips them, because its memory cap is too small for a browser. Run them on your own machine before you change a hosted page:

```sh
pip install -r requirements-ui.txt
python -m playwright install chromium   # not needed if Edge or Chrome is installed
pytest tests/ui -q
```

When you change a command, run this check to keep the JavaScript SDK in step:

```sh
python scripts/generate_bastion_js.py --check
```

Add or update a test with each behavior change. Add a line under `## Unreleased` in `CHANGELOG.md`.

## Commits and branches

Work on a branch and open a pull request against `main`. Keep one topic per pull request. Write commit subjects as a plain sentence in the imperative, such as `Fix the session timeout`. Do not merge `main` into your branch; rebase instead. Never force-push `main`. See [docs/BRANCH-PROTECTION.md](docs/BRANCH-PROTECTION.md).

## Database changes

Add an Alembic migration under `app/alembic/versions/` for any model change. A fresh install is built from the models and stamped at head, so the migration must also work on an existing database. Test it with `alembic upgrade head` from the previous revision.

## Release process

Maintainers only:

1. Move the `Unreleased` entries in `CHANGELOG.md` under `## X.Y.Z - YYYY-MM-DD`.
2. Set the version in `app/config.py` (`app_version`) and `cli/pyproject.toml`.
3. Make sure the full test suite passes.
4. Commit `Release X.Y.Z`.
5. Create an annotated tag `vX.Y.Z` on that commit.
6. Push `main` and the tag.

Versions follow semantic versioning. While below 1.0, a minor bump may break things and the CHANGELOG marks it `**Breaking:**`.

## Signing

Release tags are annotated and should be signed with `git tag -s vX.Y.Z`. Contributors may sign commits, but it is not required. Never commit secrets, keys or `.env` files; pre-commit runs gitleaks.

## Ground rules

- Keep changes small and focused.
- Do not add billing, payment-processor or hosted-service code to this repository.
- Report security problems privately, as described in [SECURITY.md](SECURITY.md).
