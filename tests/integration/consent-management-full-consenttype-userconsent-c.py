# -*- coding: utf-8 -*-
from __future__ import print_function
import pytest
import app
from app.schemas import ConsentType, UserConsent

@pytest.mark.parametrize('consent_type, version', [
    ('1', 1),
    ('2', 2)
])
def test_user_consent_create_and_get(consent_type, version):
    # Create a new consent type
    app.db.session.execute(ConsentType.insert().values(name=consent_type, version=version))
    # Get the newly created consent type
    consent_type = app.db.session.query(ConsentType).filter_by(name=consent_type).first()
    assert consent_type.version == version
    # Create a new user consent
    user_consent = UserConsent(
        user_id=123,
        consent_type_id=consent_type.id,
        created_at='2022-01-01 12:00:00'
    )
    app.db.session.add(user_consent)
    app.db.session.commit()
    # Get the newly created user consent
    user_consent = app.db.session.query(UserConsent).filter_by(user_id=123, consent_type_id=consent_type.id).first()
    assert user_consent.consent_type_id == consent_type.id
    assert user_consent.version == 1  # Version should match the consent type version

@pytest.mark.parametrize('consent_type, version', [
    ('1', 2),
    ('2', 1)
])
def test_user_consent_create_with_conflicting_version(consent_type, version):
    # Create a new user consent with a conflicting version
    with pytest.raises(app.exc.VersionConflictError):
        user_consent = UserConsent(
            user_id=123,
            consent_type_id=app.db.session.query(ConsentType).filter_by(name=consent_type).first().id,
            version=version
        )
        app.db.session.add(user_consent)
        app.db.session.commit()
