from fastapi import FastAPI, Depends
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.ext.asyncio import AsyncSession

# Importing from internal module
from app.routers.retention import retention

# Test setup and teardown
def test_retention_policy():
    # Create a new instance of the application
    app = FastAPI()

    # Define a test session
    engine = create_engine('sqlite:///test.db')
    Session = sessionmaker()
    Session.configure(bind=engine)
    session = Session()

    # Create a test retention policy
    retention_policy = retention.RetentionPolicy()
    retention_policy.add_policy('audit_log', 30)  # 30 days for audit logs

    # Add a test user and log some data
    user = session.execute(
        "INSERT INTO users (name, email) VALUES ('test', 'test@example.com')").last()
    session.commit()
    session.execute(
        "INSERT INTO audit_log (user_id, action) VALUES (1, 'test action')").last()
    session.commit()

    # Test that retention policy is applied correctly
    assert retention_policy.purge('audit_log') == 0

    # Test that retention policy is not applied to other tables
    assert retention_policy.purge('users') == 0

    # Test retention stats
    stats = retention.get_stats('audit_log')
    assert stats['total'] == 1

    # Test that stats are purged after 90 days
    from datetime import datetime, timedelta
    current_time = datetime.now()
    current_time = current_time - timedelta(days=91)
    retention_purge(current_time, 'audit_log')
    stats = retention.get_stats('audit_log')
    assert stats['total'] == 0

    # Test that purge fails when no policy exists
    assert retention_purge('unknown_table') == -1

def test_retention_purge_failure():
    # Test that purge fails if no policy exists
    assert retention_purge('audit_log') == -1

def test_retention_purge():
    # Test that purge succeeds
    assert retention_purge('audit_log') == 0

def retention_purge(table_name, table=None):
    from app.routers.retention import retention
    from datetime import date
    from datetime import timedelta
    from fastapi import FastAPI
    from sqlalchemy import func, text
    from sqlalchemy.engine import reflection
    from sqlalchemy.orm import sessionmaker, Session

    # Get the retention policy for the given table
    policy = retention.get_policy(table_name)

    # Get the current date
    today = date.today()

    # Get the date of the last purge
    last_purge = policy.last_purge

    # If this is the first time we've purged, return success
    if last_purge is None:
        # Get the retention period
        retention_period = policy.retention_period

        # Get the date of the start of the retention period
        start_date = last_purge - timedelta(days=retention_period)

        # Get all logs that are older than the start date
        query = text("SELECT id FROM {} WHERE created_at < :start_date").format(table_name)
        query = query.bind({"start_date": start_date})

        # Purge the old logs
        purge_count = session.execute(query).fetchone()
        session.commit()

        # Update the last purge date
        session.execute(
            "UPDATE retention_policy SET last_purge = :current_date", {'current_date': today})
        session.commit()

        # Return the count of purged logs
        return purge_count

    # If we've already purged, return success
    return 0
