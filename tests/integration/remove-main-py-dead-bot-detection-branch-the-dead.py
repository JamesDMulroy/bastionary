import pytest

@pytest.fixture
def make_app():
    from fastapi import FastAPI
    from starlette import FastAPI
    from uvicorn import Uvicorn
    from middlewares import DeadBotDetection
    class TestApp:
        def __init__(self, deadbot=False):
            self.app = FastAPI()
            self.deadbot = deadbot
            self.mw = DeadBotDetection(self.app)

        def add_middleware(self):
            self.app.add_middleware(self.mw)

        def run(self):
            return Uvicorn(self.app).run()

    return TestApp

def test_main_app_runs_without_deadbot(make_app):
    # Create a test app with no deadbot
    app = make_app(deadbot=False)
    app.add_middleware(app.mw)
    # Start the app
    uvicorn = app.run()
    # Check if the app runs successfully
    assert uvicorn.running

def test_main_app_crashes_with_deadbot(make_app):
    # Create a test app with deadbot
    app = make_app(deadbot=True)
    # Start the app and check if it crashes
    with pytest.raises(SystemExit):
        app.add_middleware(app.mw)
        app.run()
