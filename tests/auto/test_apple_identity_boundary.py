"""Provider-returned tokens must prove identity before account linking.
covers: BAS-001
"""
import base64
import importlib
import json
import time
from types import SimpleNamespace

import pytest


@pytest.mark.asyncio
@pytest.mark.parametrize('module_name',['services.social_auth','app.services.social_auth'])
async def test_apple_callback_rejects_unverified_identity_before_account_lookup(monkeypatch,module_name):
    # covers: BAS-001
    service=importlib.import_module(module_name)
    encode=lambda value:base64.urlsafe_b64encode(json.dumps(value).encode()).rstrip(b'=').decode()
    forged=encode({'alg':'none','typ':'JWT'})+'.'+encode({'sub':'forged-provider-user','email':'synthetic@example.invalid','email_verified':True,'iss':'https://appleid.apple.com','aud':'synthetic-client','exp':int(time.time())+60,'nonce':'synthetic-nonce'})+'.'
    called=[]

    # covers: BAS-001
    class Response:
        status=200

        # covers: BAS-001
        async def __aenter__(self):return self

        # covers: BAS-001
        async def __aexit__(self,*args):return None

        # covers: BAS-001
        async def json(self):return {'id_token':forged}

    # covers: BAS-001
    class Client:
        # covers: BAS-001
        async def __aenter__(self):return self

        # covers: BAS-001
        async def __aexit__(self,*args):return None

        # covers: BAS-001
        def post(self,url,**kwargs):
            assert url=='https://appleid.apple.com/auth/token'
            return Response()

    # covers: BAS-001
    async def account_lookup(*args,**kwargs):
        called.append(kwargs)
        return SimpleNamespace(id='must-not-be-authenticated')

    monkeypatch.setattr(service.aiohttp,'ClientSession',Client)
    monkeypatch.setattr(service,'_build_apple_client_secret',lambda:'synthetic-client-secret')
    monkeypatch.setattr(service,'get_settings',lambda:SimpleNamespace(apple_client_id='synthetic-client'))
    monkeypatch.setattr(service,'_find_or_create_oauth_user',account_lookup)
    from utils.errors import AuthError
    with pytest.raises(AuthError):
        await service.apple_callback(None,'synthetic-code','https://example.invalid/callback',state_data={'nonce':'synthetic-nonce'})
    assert called==[], 'Unverified identity reached account linking'


@pytest.fixture(params=['services.social_auth','app.services.social_auth'])
def apple_keys(request,monkeypatch):
    # covers: BAS-001
    import threading

    import jwt
    from cryptography.hazmat.primitives import hashes
    from cryptography.hazmat.primitives.asymmetric import padding, rsa
    service=importlib.import_module(request.param)
    private=rsa.generate_private_key(public_exponent=65537,key_size=2048)
    numbers=private.public_key().public_numbers()
    encode=lambda value:base64.urlsafe_b64encode(value).rstrip(b'=').decode()
    integer=lambda value:encode(value.to_bytes((value.bit_length()+7)//8,'big'))
    jwks={'keys':[{'kty':'RSA','use':'sig','alg':'RS256','kid':'synthetic-key','n':integer(numbers.n),'e':integer(numbers.e)}]}
    client=jwt.PyJWKClient('https://appleid.apple.com/auth/keys',cooldown_duration=0)
    calls=[]

    # covers: BAS-001
    def fetch():
        calls.append({'thread':threading.get_ident(),'url':client.uri})
        return jwks

    # covers: BAS-001
    def mint(overrides=None,omit=(),header_overrides=None):
        now=int(time.time())
        claims={'iss':'https://appleid.apple.com','aud':'synthetic-client','sub':'synthetic-sub','iat':now,'exp':now+60,'nonce':'synthetic-nonce','email':'signed@example.invalid','email_verified':True}
        claims.update(overrides or {})
        for key in omit:claims.pop(key,None)
        header={'alg':'RS256','kid':'synthetic-key','typ':'JWT',**(header_overrides or {})}
        signing=(encode(json.dumps(header,separators=(',',':')).encode())+'.'+encode(json.dumps(claims,separators=(',',':')).encode())).encode()
        signature=private.sign(signing,padding.PKCS1v15(),hashes.SHA256())
        return signing.decode()+'.'+encode(signature)

    monkeypatch.setattr(client,'fetch_data',fetch)
    monkeypatch.setattr(service,'_APPLE_JWKS',client)
    monkeypatch.setattr(service,'get_settings',lambda:SimpleNamespace(apple_client_id='synthetic-client'))
    return service,mint,calls


@pytest.mark.asyncio
async def test_signed_apple_identity_and_key_lookup_outside_event_loop(apple_keys):
    # covers: BAS-001
    import threading
    service,mint,calls=apple_keys
    claims=await service._verified_apple_id_claims(mint(header_overrides={'jku':'https://example.invalid/untrusted-keys'}),{'nonce':'synthetic-nonce'})
    assert claims['sub']=='synthetic-sub' and claims['aud']=='synthetic-client'
    assert calls and all(row['thread']!=threading.get_ident() for row in calls)
    assert all(row['url']=='https://appleid.apple.com/auth/keys' for row in calls)


@pytest.mark.asyncio
@pytest.mark.parametrize('changes',[
    {'iss':'https://example.invalid'}, {'aud':'other-client'},
    {'aud':['synthetic-client','other-client']}, {'exp':0},
    {'iat':int(time.time())+3600}, {'nonce':'other-nonce'},
    {'nonce':[]}, {'sub':''},
])
async def test_signed_apple_token_with_wrong_context_is_rejected(apple_keys,changes):
    # covers: BAS-001
    service,mint,_=apple_keys
    from utils.errors import AuthError
    with pytest.raises(AuthError):await service._verified_apple_id_claims(mint(changes),{'nonce':'synthetic-nonce'})


@pytest.mark.asyncio
@pytest.mark.parametrize('missing',['iss','aud','exp','iat','sub','nonce'])
async def test_apple_requires_each_identity_claim(apple_keys,missing):
    # covers: BAS-001
    service,mint,_=apple_keys
    from utils.errors import AuthError
    with pytest.raises(AuthError):await service._verified_apple_id_claims(mint(omit=[missing]),{'nonce':'synthetic-nonce'})


@pytest.mark.asyncio
async def test_apple_bad_signature_and_unknown_key_are_rejected(apple_keys):
    # covers: BAS-001
    service,mint,_=apple_keys
    from utils.errors import AuthError
    token=mint();parts=token.split('.');parts[2]=('A' if parts[2][0]!='A' else 'B')+parts[2][1:]
    with pytest.raises(AuthError):await service._verified_apple_id_claims('.'.join(parts),{'nonce':'synthetic-nonce'})
    with pytest.raises(AuthError):await service._verified_apple_id_claims(mint(header_overrides={'kid':'unknown-key'}),{'nonce':'synthetic-nonce'})


@pytest.mark.asyncio
async def test_apple_missing_flow_nonce_and_wrong_algorithm_do_not_fetch_keys(apple_keys):
    # covers: BAS-001
    service,mint,calls=apple_keys
    from utils.errors import AuthError
    with pytest.raises(AuthError):await service._verified_apple_id_claims(mint(),{})
    with pytest.raises(AuthError):await service._verified_apple_id_claims(mint(header_overrides={'alg':'HS256'}),{'nonce':'synthetic-nonce'})
    assert calls==[]


def test_apple_authorization_nonce_is_bound_to_one_use_state(apple_keys,monkeypatch):
    # covers: BAS-001
    from urllib.parse import parse_qs, urlsplit

    from utils.errors import AuthError
    service,_,_=apple_keys
    monkeypatch.setattr(service,'_pending_states',{})
    params=parse_qs(urlsplit(service.get_apple_auth_url('https://example.invalid/callback')).query)
    state=service.validate_oauth_state(params['state'][0],expected_provider='apple')
    assert state['nonce']==params['nonce'][0] and state['nonce']
    with pytest.raises(AuthError):service.validate_oauth_state(params['state'][0],expected_provider='apple')


@pytest.mark.asyncio
@pytest.mark.parametrize('verified,expected',[(False,False),('false',False),(True,True),('true',True),(1,False)])
async def test_apple_links_only_signed_email_and_strict_verified_claim(apple_keys,monkeypatch,verified,expected):
    # covers: BAS-001
    service,mint,_=apple_keys;token=mint({'email_verified':verified});captured=[]

    # covers: BAS-001
    class Context:
        status=200

        # covers: BAS-001
        async def __aenter__(self):return self

        # covers: BAS-001
        async def __aexit__(self,*args):return None

        # covers: BAS-001
        async def json(self):return {'id_token':token}

        # covers: BAS-001
        def post(self,url,**kwargs):
            assert url=='https://appleid.apple.com/auth/token'
            return Context()

    # covers: BAS-001
    async def lookup(*args,**kwargs):
        captured.append(kwargs);return SimpleNamespace(id='synthetic-user')

    monkeypatch.setattr(service.aiohttp,'ClientSession',Context)
    monkeypatch.setattr(service,'_build_apple_client_secret',lambda:'synthetic-client-secret')
    monkeypatch.setattr(service,'_find_or_create_oauth_user',lookup)
    result=await service.apple_callback(None,'synthetic-code','https://example.invalid/callback',state_data={'nonce':'synthetic-nonce'},user_payload={'email':'untrusted@example.invalid','name':{'firstName':'Synthetic'}})
    assert result.id=='synthetic-user' and len(captured)==1
    assert captured[0]['email']=='signed@example.invalid' and captured[0]['provider_id']=='synthetic-sub'
    assert captured[0]['email_verified'] is expected
