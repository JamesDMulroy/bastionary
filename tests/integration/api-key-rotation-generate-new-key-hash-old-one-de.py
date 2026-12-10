from scripts import generate_blogs

def test_generate_new_api_key():
    old_key = "1234567890"
    new_key = generate_blogs.generate_new_key(old_key)
    assert new_key != old_key

def test_rotate_api_key_failure():
    old_key = "1234567890"
    new_key = generate_blogs.generate_new_key(old_key)
    assert generate_blogs.hash_old_key(old_key) == "1234567890"
    assert new_key == old_key
