# pytest
import pytest

from sdk.go import Bastionary, Commands

def test_bastionary_happy():
    # Test that bastionary runs without erroring
    bastionary = Bastionary(
        name='TestBastionary',
        version='0.0.0',
        author='TestAuthor'
    )
    assert bastionary.run() == 0

def test_bastionary_invalid_author():
    # Test that an invalid author raises an error
    with pytest.raises(ValueError):
        Bastionary(
            name='TestBastionary',
            version='0.0.0',
            author='invalidauthor'
        ).run()
