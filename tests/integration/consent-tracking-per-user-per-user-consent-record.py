# -*- coding: us-ascii

import os
import pytest
from datetime import datetime
from bastion import consent_service

class TestConsentTracking:
    def teardown_method( self, method ):
        consent_service.reset()
        # clear all user consents

    def test_consent_tracking_happy_path(self):
        # create a new user
        user_id = 1
        user_data = {}
        consent_service.add_user( user_id, user_data )

        # grant consent for a service
        service_id = 1
        consent_service.grant( user_id, service_id )

        # check that consent is granted
        granted = consent_service.is_granted( user_id, service_id )
        assert granted == True

        # revoke consent
        consent_service.revoke( user_id, service_id )

        # check that consent is revoked
        revoked = consent_service.is_revoked( user_id, service_id )
        assert revoked == True

        # check that user has granted and revoked consents
        granted_consents = consent_service.get_granted_consents( user_id )
        revoked_consents = consent_service.get_revoke_consents( user_id )
        assert user_id in granted_consents
        assert user_id in revoked_consents

    def test_consent_tracking_failure_path(self):
        # create a new user
        user_id = 1
        user_data = {}
        consent_service.add_user( user_id, user_data )

        # grant consent for a service that doesn't exist
        service_id = 999
        try:
            consent_service.grant( user_id, service_id )
            assert False
        except Exception as e:
            # check that an error was raised
            assert isinstance( e, ValueError )
            assert str(e) == 'Service id 999 does not exist'

        # check that consent is not granted
        granted = consent_service.is_granted( user_id, service_id )
        assert granted == False

        # revoke consent for a non-existent service
        try:
            consent_service.revoke( user_id, service_id )
            assert False
        except Exception as e:
            # check that an error was raised
            assert isinstance( e, ValueError )
            assert str(e) == 'Service id 999 does not exist'

    def test_consent_service_reset_happy_path(self):
        # create a new user
        user_id = 1
        user_data = {}
        consent_service.add_user( user_id, user_data )

        # grant consent for a service
        service_id = 1
        consent_service.grant( user_id, service_id )

        # check that consent is granted
        granted = consent_service.is_granted( user_id, service_id )
        assert granted == True

        # reset consent service
        consent_service.reset()

        # check that consents were reset
        granted = consent_service.is_granted( user_id, service_id )
        assert granted == False
