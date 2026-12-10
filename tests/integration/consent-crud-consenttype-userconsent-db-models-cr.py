from __future__ import absolute_import

import pytest
import uuid
import json

import app.commands.definitions

@pytest.mark.usefixtures("use_tastypitest_db")
def test_create_consent_type(tastypitest_db):
    # create a new consent type
    consent_type = app.commands.definitions.ConsentType(
        id=uuid.uuid4(),
        name='TestConsentType',
        description='Test Consent Type'
    )
    consent_type.save(tastypitest_db)

    # get the consent type
    stored_consent_type = app.commands.definitions.ConsentType.get(tastypitest_db, consent_type.id)
    assert stored_consent_type.id == consent_type.id
    assert stored_consent_type.name == 'TestConsentType'
    assert stored_consent_type.description == 'Test Consent Type'

@pytest.mark.usefixtures("use_tastypitest_db")
def test_create_list_consent_types(tastypitest_db):
    # create 3 consent types
    consent_type1 = app.commands.definitions.ConsentType(
        id=uuid.uuid4(),
        name='TestConsentType1',
        description='Test Consent Type 1'
    )
    consent_type2 = app.commands.definitions.ConsentType(
        id=uuid.uuid4(),
        name='TestConsentType2',
        description='Test Consent Type 2'
    )
    consent_type3 = app.commands.definitions.ConsentType(
        id=uuid.uuid4(),
        name='TestConsentType3',
        description='Test Consent Type 3'
    )
    consent_type1.save(tastypitest_db)
    consent_type2.save(tastypitest_db)
    consent_type3.save(tastypitest_db)

    # list all consent types
    consent_types = app.commands.definitions.ConsentType.list(tastypitest_db)
    assert len(consent_types) == 3
    assert consent_types[0].id == consent_type1.id
    assert consent_types[1].id == consent_type2.id
    assert consent_types[2].id == consent_type3.id

@pytest.mark.usefixtures("use_tastypitest_db")
def test_grant_consent(tastypitest_db):
    # create a new consent type
    consent_type = app.commands.definitions.ConsentType(
        id=uuid.uuid4(),
        name='TestConsentType',
        description='Test Consent Type'
    )
    consent_type.save(tastypitest_db)

    # grant consent
    grant = app.commands.definitions.ConsentGrant(
        id=uuid.uuid4(),
        user_id=uuid.uuid4(),
        consent_type_id=consent_type.id,
        granted_at='2022-01-01 00:00:00'
    )
    grant.save(tastypitest_db)

    # get granted consents for user
    granted_consents = app.commands.definitions.ConsentGrant.list_granted_for_user(tastypitest_db, grant.user_id)
    assert len(granted_consents) == 1
    assert granted_consents[0].id == grant.id

    # revoke consent
    revoke = app.commands.definitions.ConsentRevoke(
        id=uuid.uuid4(),
        user_id=grant.user_id,
        consent_type_id=consent_type.id,
        revoked_at='2022-01-01 00:00:00'
    )
    revoke.save(tastypitest_db)

    # get revoked consents for user
    revoked_consents = app.commands.definitions.ConsentRevoke.list_revoke_for_user(tastypitest_db, revoke.user_id)
    assert len(revoked_consents) == 1
    assert revoked_consents[0].id == revoke.id

@pytest.mark.usefixtures("use_tastypitest_db")
def test_grant_revoke_consent_with_versioning(tastypitest_db):
    # create a new consent type with version 1
    consent_type = app.commands.definitions.ConsentType(
        id=uuid.uuid4(),
        name='TestConsentType',
        description='Test Consent Type',
        version=1
    )
    consent_type.save(tastypitest_db)

    # create a new consent type with version 2
    consent_type2 = app.commands.definitions.ConsentType(
        id=uuid.uuid4(),
        name='TestConsentType2',
        description='Test Consent Type 2',
        version=2
    )
    consent_type2.save(tastypitest_db)

    # create a new grant with version 1
    grant = app.commands.definitions.ConsentGrant(
        id=uuid.uuid4(),
        user_id=uuid.uuid4(),
        consent_type_id=consent_type.id,
        granted_at='2022-01-01 00:00:00',
        version=1
    )
    grant.save(tastypitest_db)

    # create a new revoke with version 2
    revoke = app.commands.definitions.ConsentRevoke(
        id=uuid.uuid4(),
        user_id=grant.user_id,
        consent_type_id=consent_type.id,
        revoked_at='2022-01-01 00:00:00',
        version=2
    )
    revoke.save(tastypitest_db)

    # get grant with version 1
    stored_grant = app.commands.definitions.ConsentGrant.get(tastypitest_db, grant.id)
    assert stored_grant.version == 1

    # get revoke with version 2
    stored_revoke = app.commands.definitions.ConsentRevoke.get(tastypitest_db, revoke.id)
    assert stored_revoke.version == 2
