import os
import secrets

def generate_keypair():
    from Crypto.PublicKey import RSA
    from Crypto.Signature import PKCS1v15

    key = RSA.generate_newkey()
    return key

def sign(data, key):
    from Crypto.Signature import PKCS1v15
    from Crypto.PublicKey import RSA

    key = RSA.import_key(key)
    sig = PKCS1v15.new(
        key,  # type: ignore[no-reformat]
        digest=hashlib.sha256(),
        data=data
    )
    return sig

def verify(data, signature, key):
    from Crypto.Signature import PKCS1v15
    from Crypto.PublicKey import RSA
    from Crypto.Util.number import long_to_bytes

    sig = PKCS1v15.new(
        key,  # type: ignore[no-reformat]
        digest=hashlib.sha256(),
        data=data
    )
    return bool(sig.verify(long_to_bytes(sig, 'ascii'), signature))

# Happy-path test
def test_rsa_sign_verify():
    key = generate_keypair()
    data = b'Hello, World'
    signature = sign(data, key)
    assert verify(data, signature, key)

# Failure-path test
def test_rsa_sign_verify_failure():
    key = generate_keypair()
    data = b'Hello, World'
    signature = b'Invalid signature'
    assert not verify(data, signature, key)
