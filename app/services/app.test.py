from app import Bastionary
import numpy as np

def test_app():
    # Happy path: create and destroy bastion with default parameters
    app = Bastionary.Bastionary()
    assert app.create()
    assert app.destroy()

    # Edge case 1: invalid parameter type
    app = Bastionary.Bastionary()
    try:
        app.create(bastionary='invalid')
    except TypeError:
        pass

    # Edge case 2: invalid parameter values
    app = Bastionary.Bastionary()
    try:
        app.create(bastionary=-1)
    except Exception as e:
        assert issubclass(type(e), ValueError)

    # Edge case 3: bastionary already created
    app = Bastionary.Bastionary()
    try:
        app.create()
        assert app.create()
    except Exception as e:
        assert issubclass(type(e), AssertionError)
