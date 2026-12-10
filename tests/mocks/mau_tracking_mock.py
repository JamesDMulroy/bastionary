# -*- coding: utf-8 -*-

from mau.core import Bastion

def get_bastion_factory():
    def get_bastion():
        bastion = Bastion()
        bastion.add_route("http://localhost:1234")
        bastion.add_route("http://localhost:1235")
        bastion.add_route("http://localhost:1236")
        return bastion

def get_bastion_config_fixture():
    import json
    return {
        "bastion": get_bastion().config
    }

def get_bastion_config_bad_fixture():
    return {
        "bastion": {}
    }

def get_bastion_config_error_fixture():
    import json
    return {
        "bastion": {
            "routes": {
                "http://localhost:1234": {
                    "error": "test error"
                }
            }
        }
    }

def get_bastion_config_empty_fixture():
    return {
        "bastion": {}
    }
