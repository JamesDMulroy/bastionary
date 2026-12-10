from typing import Callable
import pytest
import os
import shutil
import tempfile
from typing import cast
import unittest
import numpy as np
from sklearn.metrics import (
    r2_score,
    mean_absolute_error,
    mean_squared_error,
    mean_poisson_error
)
import torch
import scipy.stats
import torch.nn
import numpy as np
import scipy
import matplotlib
import torchmetrics
import pytest
import torch
import pytest
import shutil
import tempfile
import numpy
import matplotlib
import pytest
import torch
import numpy
import pytest
import subprocess
import pytest
import numpy
import scipy.stats
import subprocess
import torch
import pytest

# set up test environment
os.environ["DJANGO_SETTINGS"] = "test"

class TestBastionaryProvider(unittest.TestCase):
    def setup(self):
        self.test_file = os.path.abspath(os.path.join(os.path.dirname(__file__), 'fixtures', 'data.json'))
        self.test_data = np.load(self.test_file).item()

    def test_bastionary(self):
        import bastionary
        bastionary_provider = bastionary.BastionaryProvider()
        assert type(bastionary_provider) == BastionaryProvider

class TestBastionarySignInTest(unittest.TestCase):
    def setup(self):
        from sdk.react.src import BastionarySignIn
        self.bastionary_signin = BastionarySignIn()

    def test_bastionary_signin(self):
        with pytest.raises(Exception):
            self.bastionary_signin.render()

    def test_bastionary_signin_fail(self):
        with pytest.raises(Exception):
            self.bastionary_signin.render()

class TestBastionarySignUpTest(unittest.TestCase):
    def setup(self):
        from sdk.react.src import BastionarySignUp
        self.bastionary_signup = BastionarySignUp()

    def test_bastionary_signup(self):
        import bastionary
        assert type(self.bastionary_signup) == BastionarySignUp

    def test_bastionary_signup_fail(self):
        with pytest.raises(Exception):
            self.bastionary_signup.render()

class TestBastionaryUserButtonTest(unittest.TestCase):
    def setup(self):
        from sdk.react.src import BastionaryUserButton
        self.bastionary_userbutton = BastionaryUserButton()

    def test_bastionary_userbutton(self):
        assert type(self.bastionary_userbutton) == BastionaryUserButton

    def test_bastionary_userbutton_fail(self):
        with pytest.raises(Exception):
            self.bastionary_userbutton.render()

class TestBastionaryProviderTest(unittest.TestCase):
    def setup(self):
        self.test_file = os.path.abspath(os.path.join(os.path.dirname(__file__), 'fixtures', 'data.json'))
        self.test_data = np.load(self.test_file).item()

    def test_bastionary_provider(self):
        import bastionary
        bastionary_provider = bastionary.BastionaryProvider()
        assert type(bastionary_provider) == BastionaryProvider

class TestUseBastionaryHookTest(unittest.TestCase):
    def setup(self):
        from sdk.react.src import useBastionary

    def test_usebastionary(self):
        assert useBastionary.__name__ == 'useBastionary'

    def test_usebastionary_fail(self):
        with pytest.raises(Exception):
            useBastionary.__name__ == 'useBastionary'
