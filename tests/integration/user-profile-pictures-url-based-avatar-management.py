# tests/test_profile_pictures.py
import pytest
from services.profile_pictures import ProfilePicturesService

def test_happy_profile_picture_get():
    service = ProfilePicturesService("test_user1")
    assert service.get_avatar_url() == "/static/avatars/user1.jpg"

def test_clear_profile_picture():
    service = ProfilePicturesService("test_user1")
    service.clear_avatar_url()
    assert service.get_avatar_url() is None
