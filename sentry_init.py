import os
import logging

logger = logging.getLogger(__name__)

def init_sentry() -> None:
    """
    Initializes Sentry for the FastAPI application.
    
    This function is a no-op if the DSN (Sentry DSN) environment variable is not set.
    """
    dsn = os.environ.get('BASTIONARY_SENTRY_DSN') or os.environ.get('SENTRY_DSN')
    if not dsn:
        return

    env = os.environ.get('BASTIONARY_ENV', 'production')

    try:
        import sentry_sdk
        from sentry_sdk.integrations.fastapi import FastApiIntegration
        from sentry_sdk.integrations.sqlalchemy import SqlalchemyIntegration

        sentry_sdk.init(dsn=dsn, environment=env, traces_sample_rate=0.1, integrations=[FastApiIntegration(), SqlalchemyIntegration()])
        logger.info('Sentry initialised (env=%s)', env)
    except Exception as exc:
        logger.warning('Sentry init failed: %s', exc)
