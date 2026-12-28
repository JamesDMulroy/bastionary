"""The browser SDK command table must list exactly the registered commands."""
import pathlib
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parents[2]


def test_sdk_command_table_matches_registry():
    result = subprocess.run(  # noqa: PLW1510 - the test reads returncode itself
        [sys.executable, str(ROOT / "scripts" / "generate_bastion_js.py"), "--check"],
        capture_output=True,
        text=True,
        cwd=str(ROOT),
    )
    assert result.returncode == 0, result.stdout + result.stderr


def test_sdk_files_name_every_command_once():
    sys.path.insert(0, str(ROOT / "scripts"))
    try:
        import generate_bastion_js as gen
    finally:
        sys.path.pop(0)
    names = gen.command_names()
    for filename in gen.SDK_FILES:
        known = gen.existing_names((gen.SDK_DIR / filename).read_text(encoding="utf-8"))
        assert sorted(known) == names, filename
