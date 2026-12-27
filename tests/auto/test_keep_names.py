import pytest

from services.keep_names import (
    KeepNameError,
    check_entity_id,
    check_key,
    check_name,
    check_tenant_id,
)


@pytest.mark.parametrize("value", ["a", "photos", "my-app_2", "0abc", "a" * 63])
def test_check_name_accepts(value):
    assert check_name(value) == value


@pytest.mark.parametrize("value", ["", "A", "-x", "_x", "a" * 64, "a.b", "a b", "ä", None, 5])
def test_check_name_refuses(value):
    with pytest.raises(KeepNameError):
        check_name(value)


@pytest.mark.parametrize("value", ["a", "a/b/c.txt", "notes/2026/x y.md", "x" * 512, "lifecycle"])
def test_check_key_accepts(value):
    assert check_key(value) == value


@pytest.mark.parametrize("value", ["", "/a", "a//b", "a/./b", "../a", "a/..", "a\\b", "a\x00b", "a\nb", "x" * 513, None])
def test_check_key_refuses(value):
    with pytest.raises(KeepNameError):
        check_key(value)


@pytest.mark.parametrize("value", ["e1", "x" * 255])
def test_check_entity_id_accepts(value):
    assert check_entity_id(value) == value


@pytest.mark.parametrize("value", ["", "x" * 256, "a\tb", 3])
def test_check_entity_id_refuses(value):
    with pytest.raises(KeepNameError):
        check_entity_id(value)


@pytest.mark.parametrize("value", ["550e8400-e29b-41d4-a716-446655440000", "u1"])
def test_check_tenant_id_accepts(value):
    assert check_tenant_id(value) == value


@pytest.mark.parametrize("value", ["", "a/b", "a" * 37, "a_b"])
def test_check_tenant_id_refuses(value):
    with pytest.raises(KeepNameError):
        check_tenant_id(value)


def test_keep_name_error_is_value_error_and_has_field():
    with pytest.raises(KeepNameError) as bucket_error:
        check_name("A")
    with pytest.raises(KeepNameError) as app_error:
        check_name("A", field="app")
    with pytest.raises(KeepNameError) as key_error:
        check_key("/a")

    assert isinstance(bucket_error.value, ValueError)
    assert bucket_error.value.field == "bucket"
    assert app_error.value.field == "app"
    assert key_error.value.field == "key"
