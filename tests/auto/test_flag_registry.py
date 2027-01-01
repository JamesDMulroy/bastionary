"""The flag registry names every switch in the code, and no release switch outlives its sunset."""
import re
from datetime import date
from pathlib import Path

from flag_registry import FLAGS, KINDS

from config import Settings

APP = Path(__file__).resolve().parents[2] / "app"
ENV_TOGGLE = re.compile(
    r"""os\.(?:environ\.get|getenv)\(\s*["']([A-Z0-9_]+)["']\s*,\s*["'](?:true|false|0|1)["']""",
    re.IGNORECASE,
)


def _setting_switches() -> set[str]:
    out = set()
    for name, field in Settings.model_fields.items():
        if "bool" in str(field.annotation):
            out.add(name)
    return out


def _env_switches() -> set[str]:
    out = set()
    for f in APP.rglob("*.py"):
        out.update(ENV_TOGGLE.findall(f.read_text(encoding="utf-8", errors="replace")))
    return out


def test_every_switch_is_registered_and_every_entry_exists():
    registered = {f.name for f in FLAGS}
    in_code = _setting_switches() | _env_switches()
    assert in_code - registered == set(), "switches missing from app/flag_registry.py"
    assert registered - in_code == set(), "registry entries with no switch in the code"
    assert len(registered) == len(FLAGS), "duplicate registry entries"


def test_entries_are_complete():
    for f in FLAGS:
        assert f.kind in KINDS, f.name
        assert f.owner and f.purpose, f.name
        assert (f.sunset is not None) == (f.kind == "release"), f.name


def test_no_release_switch_is_past_its_sunset():
    late = [(f.name, f.sunset.isoformat()) for f in FLAGS if f.sunset and f.sunset < date.today()]
    assert late == [], f"remove these switches or re-date them with a reason: {late}"
