import requests
from app.routers.zone_segmentation import zone_segmentation

def test_zone_segmentation_status_happy_path():
    url = f"{zone_segmentation.get_base_url()}/api/zone-segmentation/status"
    response = requests.get(url)
    assert response.status_code == 200

def test_zone_segmentation_status_unhappy_path():
    url = f"{zone_segmentation.get_base_url()}/api/zone-segmentation/status"
    response = requests.get(url, timeout=1)
    assert response.status_code == 504
