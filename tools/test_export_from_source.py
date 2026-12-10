from pathlib import Path

from export_from_source import export


def source_tree(base: Path) -> Path:
    src = base / "source"
    (src / "app").mkdir(parents=True)
    (src / "app" / "main.py").write_text("print('ok')\n", encoding="utf-8")
    (src / "app" / "billing.py").write_text("billing\n", encoding="utf-8")
    (src / "README.md").write_text("canonical readme\n", encoding="utf-8")
    (src / "docs").mkdir()
    (src / "docs" / "guide.md").write_text("guide\n", encoding="utf-8")
    return src


def export_root(base: Path) -> Path:
    dest = base / "export"
    (dest / "tools").mkdir(parents=True)
    (dest / "tools" / "export-excludes.txt").write_text("**/billing/**\n", encoding="utf-8")
    (dest / "tools" / "export-keep.txt").write_text("README.md\nLICENSE\nCHANGELOG.md\nQUICKSTART-CHECK.md\ndocs/authored.md\n", encoding="utf-8")
    (dest / "app").mkdir()
    (dest / "app" / "old.py").write_text("old\n", encoding="utf-8")
    (dest / "README.md").write_text("project readme\n", encoding="utf-8")
    (dest / "docs").mkdir()
    (dest / "docs" / "authored.md").write_text("keep this\n", encoding="utf-8")
    return dest


def test_excludes_applied_and_keep_files_survive(tmp_path, capsys):
    src = source_tree(tmp_path)
    dest = export_root(tmp_path)
    assert export(src, dest, True) == 0
    assert (dest / "app" / "main.py").exists()
    assert not (dest / "app" / "billing.py").exists()
    assert not (dest / "app" / "old.py").exists()
    assert (dest / "README.md").read_text(encoding="utf-8") == "project readme\n"
    assert (dest / "docs" / "authored.md").read_text(encoding="utf-8") == "keep this\n"
    assert "guide.md" in capsys.readouterr().out


def test_secret_scan_fails_on_planted_fake_key(tmp_path, capsys):
    src = source_tree(tmp_path)
    planted = "sk_live_" + "fakevalue123"
    (src / "app" / "main.py").write_text(f"TOKEN = '{planted}'\n", encoding="utf-8")
    dest = export_root(tmp_path)
    assert export(src, dest, True) == 1
    output = capsys.readouterr().err
    assert "app/main.py:1" in output
    assert planted not in output


def test_dry_run_writes_nothing(tmp_path, capsys):
    src = source_tree(tmp_path)
    dest = export_root(tmp_path)
    before = {p.relative_to(dest).as_posix(): p.read_bytes()
              for p in dest.rglob("*") if p.is_file()}
    assert export(src, dest, False) == 0
    after = {p.relative_to(dest).as_posix(): p.read_bytes()
             for p in dest.rglob("*") if p.is_file()}
    assert after == before
    output = capsys.readouterr().out
    assert "app/main.py" in output
    assert "app/old.py" in output
