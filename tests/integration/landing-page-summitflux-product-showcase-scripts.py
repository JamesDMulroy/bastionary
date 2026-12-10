# tests/test_integration_landing.py
import pytest
from scripts import generate_blogs

@pytest.mark.parametrize('title', ['test'])
def test_landing_page_title(title):
    generate_blogs.main(['-t', title, '-o', 'tests/landing_page_out'])

@pytest.mark.parametrize('title', ['invalid-title'])
def test_landing_page_invalid_title(title):
    with pytest.raises(SystemExit):
        generate_blogs.main(['-t', title, '-o', 'tests/landing_page_out'])
