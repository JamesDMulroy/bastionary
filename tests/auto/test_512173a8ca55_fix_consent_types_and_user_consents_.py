
from pathlib import Path

_MIG = Path(__file__).resolve().parents[2] / 'app' / 'alembic' / 'versions' / '512173a8ca55_fix_consent_types_and_user_consents_.py'

def test_file_exists():
    assert _MIG.is_file()

def test_revision_ids():
    src = _MIG.read_text(encoding='utf-8')
    assert "revision: str = '512173a8ca55'" in src or "revision = '512173a8ca55'" in src
    assert "down_revision" in src and "'bbe912687aa5'" in src

def test_defines_callables():
    src = _MIG.read_text(encoding='utf-8')
    assert 'def upgrade' in src
    assert 'def downgrade' in src

def test_mentions_tables():
    src = _MIG.read_text(encoding='utf-8')
    assert 'consent_types' in src
    assert 'user_consents' in src
