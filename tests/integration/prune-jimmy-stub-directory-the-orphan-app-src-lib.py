import ast
import os
import pathlib
from unittest import mock
from tests.testlib import (
    BaseTest,
    assert_equal,
    assert_is_instance,
    assert_not_none,
    patch,
    run_subprocess,
    set_test_data,
    write_test_data
)

from app.bastionary import prune_jimmy_stub

class TestPruneJimmyStub(BaseTest):
    def test_prune_jimmy_stub(self):
        # Arrange
        root = os.path.dirname(__file__)
        stub_path = os.path.join(root, 'src', 'lib')
        self.assertTrue(os.path.exists(stub_path))

        # Act
        with patch('os.remove'):
            # Mock `os.remove` to prevent actual file removal
            result = prune_jimmy_stub(root)

        # Assert
        self.assertTrue(result)
        self.assertFalse(os.path.exists(stub_path))

    def test_prune_jimmy_stub_missing(self):
        # Arrange
        root = 'non-existent-path'
        self.assertFalse(os.path.exists(os.path.join(root, 'src', 'lib')))

        # Act
        result = prune_jimmy_stub(root)

        # Assert
        self.assertFalse(result)
