# -*- coding: utf-8 -*-

import requests
from ast import literal_eval
import json
import time
from app.routers.vpn_detection import VpnDetectionService

class TestVpnDetection:
    def test_success(self):
        service = VpnDetectionService()
        ip = '1.1.1.1'
        response = service.lookup(ip)
        assert response['result'] == 'not_vpn'
        assert response['asn'] == 'as15121'

    def test_failure(self):
        service = VpnDetectionService()
        ip = '8.8.8.8'
        response = service.lookup(ip)
        assert response['result'] == 'no_geoip'
        assert response['message'] == 'GeoIP not available'

class AuditLogHelper:
    def annotate_audit(self, data):
        return json.dumps(data, indent=4)

def annotate_audit(data):
    return AuditLogHelper().annotate_audit(data)
