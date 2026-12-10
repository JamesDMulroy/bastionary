import pytest
from . import captcha
import numpy as np

def test_captcha_valid():
    captcha_obj = captcha.Captcha('abc123')
    assert captcha_obj.solve() == 'abc123'

def test_captcha_empty():
    captcha_obj = captcha.Captcha('')
    with pytest.raises(captcha.CaptchaError):
        captcha_obj.solve()

def test_captcha_long():
    captcha_obj = captcha.Captcha('a' * 1000)
    with pytest.raises(captcha.CaptchaError):
        captcha_obj.solve()
