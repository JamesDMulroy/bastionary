# app/services/social_providers.py

class SocialProviders:
    def __init__(self):
        self.providers = {
            'google': {
                'client_id': 'YOUR_GOOGLE_CLIENT_ID',
                'client_secret': 'YOUR_GOOGLE_CLIENT_SECRET',
                'auth_url': 'https://accounts.google.com/o/oauth2/auth',
                'token_url': 'https://accounts.google.com/o/oauth2/token',
                'userinfo_url': 'https://www.googleapis.com/oauth2/v1/userinfo'
            },
            'facebook': {
                'client_id': 'YOUR_FACEBOOK_CLIENT_ID',
                'client_secret': 'YOUR_FACEBOOK_CLIENT_SECRET',
                'auth_url': 'https://www.facebook.com/v12.0/dialog/oauth',
                'token_url': 'https://graph.facebook.com/v12.0/oauth/access_token',
                'userinfo_url': 'https://graph.facebook.com/v12.0/me'
            },
            'github': {
                'client_id': 'YOUR_GITHUB_CLIENT_ID',
                'client_secret': 'YOUR_GITHUB_CLIENT_SECRET',
                'auth_url': 'https://github.com/login/oauth/authorize',
                'token_url': 'https://github.com/login/oauth/access_token',
                'userinfo_url': 'https://api.github.com/user'
            }
        }

    def get_provider(self, provider_name):
        return self.providers.get(provider_name, None)