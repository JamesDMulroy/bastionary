import json
from pathlib import Path


def test_tracked_catalogs_have_flat_english_reference_keys():
    root = Path(__file__).resolve().parents[1] / "i18n"
    english = json.loads((root / "en.json").read_text(encoding="utf-8"))
    catalogs = sorted(root.glob("*.json"))
    assert len(catalogs) > 1
    for path in catalogs:
        messages = json.loads(path.read_text(encoding="utf-8"))
        assert isinstance(messages, dict), path.name
        assert messages.keys() <= english.keys(), path.name
        assert all(isinstance(value, str) for value in messages.values()), path.name
