from saml_catalog import saml2

# Create a SAML 2.0 assertion with custom attributes and conditions
 attributes = {
    'email': 'john.doe@example.com',
    'nameid': 'john_doe'
}

conditions = [
    saml2.Condition(
        name='Conditions',
        issuer='https://myidp.example.com',
        attributes={'version': 1}
    )
]

assertion = saml2.ASSERTION(
    issuer='https://myidp.example.com',
    conditions=conditions,
    attributes=attributes
)

# Sign the assertion with a key pair
key = saml2.RSAPrivateKey(
    private_key=saml2.RSAPrivateKey.from_pem('path/to/private_key.pem'),
    public_key=saml2.RSAPublicKey.from_pem('path/to/public_key.pem')
)

signed_assertion = assertion.sign(key)
