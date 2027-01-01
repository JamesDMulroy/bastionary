"""Keep docs/DATABASE-ACCESS.md true: one database role, reachable only by the API.

Bastionary relies on application checks instead of Postgres row-level
security. That holds only while nothing but the API can reach the tables.
"""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
ROLE_SQL = re.compile(r"\b(CREATE\s+(ROLE|USER)|GRANT\s|ALTER\s+DEFAULT\s+PRIVILEGES)", re.IGNORECASE)
TABLE_SERVERS = ("postgrest", "supabase", "pg_graphql", "hasura")


def test_migrations_create_no_role_and_grant_nothing():
    hits = []
    for f in sorted((ROOT / "app" / "alembic" / "versions").glob("*.py")):
        for n, line in enumerate(f.read_text(encoding="utf-8").splitlines(), 1):
            if ROLE_SQL.search(line):
                hits.append(f"{f.name}:{n}")
    assert hits == [], hits


def test_database_publishes_no_port():
    text = (ROOT / "docker-compose.yml").read_text(encoding="utf-8")
    db = re.search(r"^  db:\n((?:    .*\n|\s*\n)*)", text, re.MULTILINE)
    assert db, "no db service in docker-compose.yml"
    assert not re.search(r"^    ports:", db.group(1), re.MULTILINE)


def test_no_dependency_serves_tables_directly():
    for req in ("requirements.txt", "requirements-dev.txt"):
        text = (ROOT / req).read_text(encoding="utf-8").lower()
        assert not [t for t in TABLE_SERVERS if t in text], req


def test_the_isolation_tests_the_decision_names_exist():
    doc = (ROOT / "docs" / "DATABASE-ACCESS.md").read_text(encoding="utf-8")
    named = re.findall(r"`(tests/auto/[\w.]+\.py)`", doc)
    assert len(named) >= 5
    assert [p for p in named if not (ROOT / p).exists()] == []
