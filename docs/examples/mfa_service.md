from mfa_service import run

config = {
    "secret_key": "your_secret_key_here",
    "issuer": "your_issuer_here",
    "audience": "your_audience_here",
    "lifetime": 300  # Lifetime of the token in seconds
}

service = run(config)

# Use the service to generate a 2FA token
token = service.generate_token()

print(token)
