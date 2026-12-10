import pytest

import numpy as np
from sdk.typescript.src.index import Modal, ConfirmationDialog

class TestModalFeature:

    def test_confirmation_dialog_ok(self):
        confirm = ConfirmationDialog()
        confirm.show('Do you want to delete this item?')
        assert confirm.get_confirmation() == True

    def test_confirmation_dialog_ko(self):
        confirm = ConfirmationDialog()
        confirm.show('Do you want to delete this item?')
        assert confirm.get_confirmation() == False
