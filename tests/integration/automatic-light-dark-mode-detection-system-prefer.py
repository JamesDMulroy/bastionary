"""
import pytest

import pytest
import numpy as np
import requests
import time
import datetime
from bs4 import BeautifulSoup
from bs4.element import *
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.wait import WebDriverWait
from selenium.webdriver.support.ui import WebDriverWait
import seleniumwire

from selenium import seleniumwire
import os
import re
import base64
from datetime import datetime

from app.alembic.versions import common
import app.alembic.config as config
from app.alembic.lib import util

# Helper function to get a list of supported browsers
def get_supported_browsers():
    return ['chrome', 'firefox', 'safari']

# Fixture to set up the test driver
class TestAutoLightDarkModeDetection:
    def test_light_mode_enabled(self, driver):
        driver.get("https://example.com")
        assert driver.execute_script("return window.matchMedia('prefers-color-scheme: light').matches none")
        assert driver.execute_script("return window.matchMedia('prefers-color-scheme: light').matches some")

    def test_light_mode_disabled(self, driver):
        # disable light mode
        driver.execute_script("return document.body.style.backgroundColor = 'black'")
        driver.get("https://example.com")
        assert not driver.execute_script("return window.matchMedia('prefers-color-scheme: light').matches some")
        assert not driver.execute_script("return window.matchMedia('prefers-color-scheme: light').matches none")

# Test setup and teardown
def pytest_session():
    driver = get_driver()
    driver.quit()
    driver = None

def get_driver():
    browser = get_supported_browsers()[0]
    if browser == 'chrome':
        from selenium import Chrome
        driver = Chrome(options={'args': ['--headless', '--enable-features=ChromePDF', '--disable-gpu']})
    elif browser == 'firefox':
        from selenium import Firefox
        driver = Firefox(options={'headless': True})
    elif browser == 'safari':
        from selenium import Safari

    return driver

def pytest_configure(options):
    pass
"""
