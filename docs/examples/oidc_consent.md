from oidc_consent import OidcClient, OidcConfig, OidcClientException

class MyOidcClient(OidcClient):
    def __init__(self, config):
        super().__init__(config)
        self.scopes = ["openid", "profile"]

    def get_user_info(self):
        try:
            token = self.get_token()
            return self.get_user_info_from_token(token)
        except OidcClientException as e:
            return None

# Create a configuration object
config = OidcConfig(client_id="client_id",
                    client_secret="client_secret",
                    issuer="issuer_url",
                    redirect_uri="redirect_uri",
                    token_endpoint="token_endpoint",
                    user_info_endpoint="user_info_endpoint")

# Create a client object
client = MyOidcClient(config)

# Get user info
userinfo = client.get_user_info()
if userinfo:
    print(userinfo)
else:
    print("Failed to get user info")
