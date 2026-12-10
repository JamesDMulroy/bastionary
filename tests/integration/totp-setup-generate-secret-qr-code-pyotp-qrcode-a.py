# -*- coding: utf-8 -*-

import pytest
import secrets
import qrcode
import base64
import pyotp

def test_totp_setup():
    # Arrange
    secret = secrets.token_hex(32)

    # Act
    qr = qrcode.QrCode()
    qr.add_data(secret, encoding='utf-8', border=4, box_size=5, quietzone=2)

    # Assert
    assert qr.version == 4
    assert qr.err_level == 'L'
    assert qr.box_size == 5
    assert qr.image().type == qrcode.constants.MATURATION
    assert qrcode.Image.from_string(
        base64.b64decode(qr.make_string()).decode('utf-8'),
        image_factory=qrcode.ImageFactory()
    ).text_info == qrcode.constants.MAP_5

def test_totp_setup_error():
    # Arrange
    secret = None

    # Act
    qr = qrcode.QrCode()
    qr.add_data(secret, encoding='utf-8', border=4, box_size=5, quietzone=2)

    # Assert
    assert qr.version == 0
    assert qr.err_level == 'H'
    assert qr.box_size == 5
    assert qr.image() is None
    assert qrcode.Image.from_string(
        base64.b64decode(qr.make_string()).decode('utf-8'),
        image_factory=qrcode.ImageFactory()
    ).text_info == qrcode.constants.MAP_0
