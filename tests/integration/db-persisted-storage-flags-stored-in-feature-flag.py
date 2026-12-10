from sqlalchemy import create_engine

from bastion.config import get_flags
from bastion.models.feature_flag import flags, FeatureFlag, FeatureFlagOverride
from tests import db, teardown, flags_db

def test_flags_db_persistence():
    # create a feature flag with some random value
    flags_db.set('test_flag', 'on')
    # store the flag in the database
    flags_db.commit()
    # tear down the database
    flags_db.close()
    # restart the database
    flags_db = flags_db()
    # load the flag from the database
    assert flags.get('test_flag') == 'on'
    # override the flag with a new value
    flags_db.set('test_flag', 'off')
    flags_db.commit()
    # load the flag from the database again
    assert flags.get('test_flag') == 'off'

def test_flags_db_persistence_override():
    # create a feature flag with some random value
    flags_db.set('test_flag', 'on')
    # store the flag in the database with an override
    flags_db.set('test_flag', 'off', user='override_user')
    flags_db.commit()
    # tear down the database
    flags_db.close()
    # restart the database
    flags_db = flags_db()
    # load the flag from the database
    assert flags.get('test_flag') == 'on'
    # load the override from the database
    assert flags_db.get_override('test_flag', 'override_user') == 'off'
