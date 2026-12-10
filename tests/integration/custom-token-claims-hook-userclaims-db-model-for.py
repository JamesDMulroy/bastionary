# -*- coding: utf-8 -*-
import pytest

def test_custom_claims_service():
    from sdk.python.bastionary.client import Client
    from app.services.auth_hooks import CustomClaimsService

    # Happy path
    with Client() as bastionary:
        # Create a user
        user_data = {
            'name': 'John Doe',
            'email': 'john.doe@example.com'
        }
        response = bastionary.users.create(user_data)
        assert response.status_code == 200
        assert response.json == {'data': 'Created'}

        # Get claims for user
        claims_response = bastionary.claims.get_for_user(user_data['email'])
        assert claims_response.status_code == 200
        assert claims_response.json == {'claims': ['claim1', 'claim2']}

        # Update claims for user
        custom_claims = CustomClaimsService(user_data['email'])
        custom_claims.add('claim1', 'value1')
        custom_claims.add('claim2', 'value2')
        response = claims_response.json['claims']
        response['claim1'] = 'value1'
        response['claim2'] = 'value2'
        claims_response = claims_response.json
        claims_response['claims'] = response

        # Get updated claims for user
        updated_claims_response = bastionary.claims.get_for_user(user_data['email'])
        assert updated_claims_response.status_code == 200
        assert updated_claims_response.json == claims_response

    # Failure path
    with pytest.raises(requests.exceptions.HTTPError) as e:
        CustomClaimsService('invalid_email@example.com')
        assert e.status == 404
