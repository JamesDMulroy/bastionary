# Style guide

Python tooling is configured in [ruff.toml](../ruff.toml) (Python 3.12
target and a 120-character line limit) and [pytest.ini](../pytest.ini).
For a prepared contributor environment, use `ruff check app` for lint,
`ruff format --check <changed-python-paths>` to check formatting without
rewriting files, and `pytest <focused-test-path>` for the scoped tests.
Report only the commands and checks actually run.

For the static Admin UI, follow nearby HTML/CSS/JavaScript conventions,
use semantic elements and retain keyboard behavior. Keep formatting
changes separate from behavioral ones where practical.
