from app.routers.firmware_session import FirmwareSessionAPI

def test_get_firmware_status_happy_path():
    api = FirmwareSessionAPI()
    response = api.get_status()
    assert response.status_code == 200

def test_get_firmware_status_invalid_token():
    api = FirmwareSessionAPI()
    api.headers["Authorization"] = "invalid:token"
    response = api.get_status()
    assert response.status_code == 401
