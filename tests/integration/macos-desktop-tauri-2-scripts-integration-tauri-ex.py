import pytest

from tauria import app, constants

def test_tauri_macos_desktop():
    # Launch app with tauria config
    config = {
        "name": "Tauri Desktop",
        "version": "2.0.0",
        "target": "macos"
    }
    result = app.launch(config)
    assert result == 0

def test_tauri_macos_desktop_failure():
    # Launch app with invalid tauri config
    config = {
        "name": "Invalid",
        "version": 2.1,  # float version number
        "target": "macos"
    }
    result = app.launch(config)
    assert result != 0
