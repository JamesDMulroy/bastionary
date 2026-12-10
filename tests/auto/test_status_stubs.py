from pathlib import Path
import re


def test_status_stub_payloads_removed():
    routers_dir = Path("app/routers")
    stub_pattern = re.compile(r'@router\.get\("/status"\)[\s\S]{0,500}?todo')

    offenders = []
    for path in routers_dir.glob("*.py"):
        text = path.read_text(encoding="utf-8")
        if stub_pattern.search(text):
            offenders.append(path.as_posix())

    assert offenders == []
