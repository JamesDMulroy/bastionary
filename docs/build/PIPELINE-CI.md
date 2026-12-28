# Checks before a merge

Bastionary is a Python service that you run from source or from the Docker
image. Nothing is compiled, so there is no installer and nothing to sign.

Run these from the repository root before you open a pull request:

```bash
pip install -r requirements.txt -r requirements-dev.txt
pytest tests -q
```

- `pytest tests -q` runs the unit and integration tests. Tests that need an
  outside service (a real database or mail server) are skipped when that
  service isn't configured.

To build the container image locally:

```bash
docker build -t bastionary .
```

The image runs on any Linux host with Docker or Podman; `docker-compose.yml`
starts it with PostgreSQL.

`ruff.toml` holds the lint rules. The existing code does not pass them yet, so
lint is advisory: run `ruff check <files you changed>` and keep your own changes clean.
