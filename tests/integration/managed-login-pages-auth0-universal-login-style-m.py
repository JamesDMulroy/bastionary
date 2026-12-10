import pytest

from app.definitions import Auth0UniversalLogin, Auth0UniversalLoginConfig

class TestUniversalLogin:

    def test_universal_login_success(self):
        auth0_config = Auth0UniversalLoginConfig(
            client_id='your_client_id',
            domain='your_domain',
            token_endpoint='your_token_endpoint',
            redirect_uri='your_redirect_uri',
            scope='openid',
            state='12345',
            realm='your_realm',
            login_button_text='Login with Auth0'
        )
        login_widget = Auth0UniversalLogin(auth_config=auth_config)
        response = login_widget.render()
        assert response.status_code == 200

    def test_universal_login_failure(self):
        with pytest.raises(Exception):
            auth0_config = Auth0UniversalLoginConfig(
                client_id='your_client_id',
                domain='your_domain',
                token_endpoint='your_token_endpoint',
                redirect_uri='your_redirect_uri',
                scope='openid',
                state='12345',
                realm='your_realm',
                login_button_text='Login with Auth0'
            )
            login_widget = Auth0UniversalLogin(auth_config=auth_config)
            login_widget.render()
