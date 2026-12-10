import pytest
from pathlib import Path
from magic_link import magic_link

class TestMagicLink:
    def test_happy_path(self):
        link = magic_link.Link.from_path('data/README.md')
        assert link.text == 'Hello, world!'

    def test_empty_link(self):
        link = magic_link.Link.from_path('data/empty.md')
        assert link is None

    def test_nonexisting_link(self):
        link = magic_link.Link.from_path('data/nonexisting.md')
        assert link is None
