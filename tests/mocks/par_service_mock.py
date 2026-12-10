from __future__ import absolute_import
import random
from bastion.par_service import constants

def get_bps_config():
    return {
        'name': constants.BPS_SERVICE_NAME,
        'version': '0.1.0',
        'description': 'Bastion service description',
        'tags': ['service1', 'service2'],
        'options': {
            'option1': 'value1',
            'option2': 'value2'
        }
    }

def get_bps_config_dict():
    config = get_bps_config()
    config['config_type'] = 'json'
    return config

def get_bps_service():
    from bastion.par_service import ParService
    return ParService(constants.BPS_SERVICE_NAME, get_bps_config())

def get_bps_service_dict():
    service = get_bps_service()
    return service.__dict__
