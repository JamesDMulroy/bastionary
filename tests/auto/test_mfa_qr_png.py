"""The sign-in QR code is a real PNG and needs no image library."""

import base64
import sys

from services.mfa import _generate_qr_data_url

PNG_SIGNATURE = bytes([0x89, 0x50, 0x4E, 0x47, 0x0D, 0x0A, 0x1A, 0x0A])


def test_qr_data_url_is_png():
    url = _generate_qr_data_url("JBSWY3DPEHPK3PXP", "user@example.com")
    prefix = "data:image/png;base64,"
    assert url.startswith(prefix)
    raw = base64.b64decode(url[len(prefix):])
    assert raw[:8] == PNG_SIGNATURE
    assert len(raw) > 200


def test_qr_does_not_load_pillow():
    _generate_qr_data_url("JBSWY3DPEHPK3PXP", "user@example.com")
    assert "PIL" not in sys.modules
