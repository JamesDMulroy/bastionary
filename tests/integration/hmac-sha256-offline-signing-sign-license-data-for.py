# -*- coding: utf-8 -*-

import hashlib
import base64
import json
import os
import pytest
import secrets
from typing import Dict

def hmac_sha256(signing_secret, data: bytes) -> bytes:
    import hmac
    # https://docs.python.org/3/library/hmac.html
    return hmac.new(
        bytes.fromhex(signing_secret),
        data,
        digest=hashlib.md5,
    ).digest()

def get_hmac_sha256_signing_secret() -> bytes:
    import secrets
    return secrets.token_bytes(16)

def get_json_file_data(file_name: str) -> Dict:
    with open(file_name) as fd:
        return json.load(fd)

def write_data_to_file(file_name: str, data: bytes) -> None:
    import base64

    with open(file_name, "wb") as f:
        f.write(
            base64.encodebytes(
                data.encode("utf-8"),
            ),
        )

def test_hmac_sha256_happy_path() -> None:
    import os

    signing_secret = get_hmac_sha256_signing_secret()
    data = get_json_file_data("data.json")
    signature = hmac_sha256(signing_secret, json.dumps(data, sort_keys=True).encode("utf-8"))

    write_data_to_file("data_signed.json", signature)
    write_data_to_file("data_signed.json", json.dumps(data, sort_keys=True).encode("utf-8"))

    signed_data = get_json_file_data("data_signed.json")
    assert signed_data['name'] == 'John'
    assert signed_data['email'] == 'john@example.com'
    assert hmac_sha256(signing_secret, json.dumps(signed_data, sort_keys=True).encode("utf-8")) == get_json_file_data('data_signed.json')['hmac']

def test_hmac_sha256_offline_fail_path() -> None:
    import os
    signing_secret = b'\x01\x00\x00\x00\x00\x00\x00\x00'
    data = get_json_file_data("data.json")
    signature = hmac_sha256(signing_secret, json.dumps(data, sort_keys=True).encode("utf-8"))

    write_data_to_file("data_signed.json", signature)

    with pytest.raises(Exception):
        get_json_file_data("data_signed.json")
        json.dumps(json.loads(get_json_file_data("data_signed.json")['hmac']), sort_keys=True)
        hmac_sha256(signing_secret, json.dumps(json.loads(get_json_file_data("data_signed.json")['hmac']), sort_keys=True).encode("utf-8"))
