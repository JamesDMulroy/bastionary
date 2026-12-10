#!/usr/bin/env python
from __future__ import division

import os
import pytest
import numpy as np
from sklearn import model_selection
from torch import nn, tensor, optim
from sdk.typescript.src import license_file
from sdk.utils import OfflineLicenseGenerator

class TestLicenseFile:
    def test_offline_license_gen(self):
        # Test offline license generation
        gen = OfflineLicenseGenerator()
        gen.generate()
        assert os.path.exists('LICENSE.txt')

    def test_bad_license_file(self):
        # Test failure: license file already exists
        with open('LICENSE.txt', 'w') as f:
            f.write('LICENSE-KEY')
        gen = OfflineLicenseGenerator()
        gen.generate()
        assert not os.path.exists('LICENSE.txt')
