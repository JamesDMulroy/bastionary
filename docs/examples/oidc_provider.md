import oidc_provider
import requests
import json

client_id = "client-id"
client_secret = "client-secret"
auth_url = "https://your-authorize-url.com"
scope = "openid profile email"

oidc = oidc_provider.OIDC(client_id, client_secret, auth_url)
oidc.set_scope(scope)

token_response = oidc.authorize()
if token_response["access_token"]:
    user_info = oidc.get_user_info(token_response["access_token"])
    print(json.dumps(user_info, indent=4))
else:
    print(token_response["error"])
