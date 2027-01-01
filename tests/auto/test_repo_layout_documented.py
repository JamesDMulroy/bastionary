"""docs/REPO-LAYOUT.md lists every top-level folder, and only real ones."""
import re
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
DOC = ROOT / "docs" / "REPO-LAYOUT.md"


def _tracked_folders() -> set[str]:
    out = subprocess.run(["git", "ls-files"], cwd=ROOT, capture_output=True, text=True, check=False)
    if out.returncode != 0:
        pytest.skip("not a git checkout")
    return {p.split("/")[0] for p in out.stdout.splitlines() if "/" in p and not p.startswith(".")}


def test_every_top_level_folder_is_documented():
    rows = set(re.findall(r"^\| `([^`/]+)/` \|", DOC.read_text(encoding="utf-8"), re.MULTILINE))
    assert rows == _tracked_folders()


def test_files_the_doc_points_to_exist():
    for ref in re.findall(r"`((?:docs/|app/|clients/|servers/)[^`]+\.md)`", DOC.read_text(encoding="utf-8")):
        assert (ROOT / ref).exists(), ref
    for ref in ("Dockerfile", "docker-compose.yml"):
        assert (ROOT / ref).exists(), ref
