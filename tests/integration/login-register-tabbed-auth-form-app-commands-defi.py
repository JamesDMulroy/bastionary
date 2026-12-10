from typing import Callable

def test_login_form():
    # Test that the login form is properly rendered
    # GIVEN
    import dash_app
    # WHEN
    page = dash_app.login_tabbed_form()
    # THEN
    assert page.title == 'Login'
    assert page.layout.layout.__dict__ == {
        'type': 'container',
        'children': [
            {
                'type': 'div',
                'children': [
                    {
                        'type': 'form',
                        'children': [
                            {
                                'type': 'div',
                                'children': [
                                    'Email: <input type="text" placeholder="Enter email" name="email">',
                                    'Password: <input type="password" placeholder="Enter password" name="password">',
                                    'Username: <input type="text" placeholder="Enter username" name="username">',
                                    '<button type="submit">Login</button>'
                                ]
                            }
                        ]
                    }
                ]
            }
        ]
    }

def test_invalid_login_request():
    # Test that an invalid email or username raises an error
    # GIVEN
    import dash_app
    # WHEN
    def raise_error():
        dash_app.login('invalid_email.com', 'invalid_password')
    # THEN
    with pytest.raises(Exception):
        raise_error()
    # WHEN
    def login_success():
        dash_app.login('valid_email', 'valid_password')
    # THEN
    assert login_success() == 'logged in'
