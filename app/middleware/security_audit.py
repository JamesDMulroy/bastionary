"""Audit HTTP denials without reading request or response bodies."""
# covers: BAS-033
import json
import logging
import uuid
from datetime import UTC

from services.security_audit import (
    AuditPersistenceError,
    current_security_scope,
    record_event,
)
from starlette.responses import JSONResponse
from starlette.types import ASGIApp, Message, Receive, Scope, Send

logger = logging.getLogger(__name__)


class SecurityAuditMiddleware:
    def __init__(self, app: ASGIApp):
        # covers: BAS-033
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send):
        # covers: BAS-033
        if scope['type'] != 'http':
            await self.app(scope, receive, send)
            return
        request_id = str(uuid.uuid4())
        scope.setdefault('state', {})['security_request_id'] = request_id
        context = current_security_scope.set(scope)
        replaced_response = False

        async def audited_send(message: Message):
            # covers: BAS-033
            nonlocal replaced_response
            if replaced_response:
                return
            if message['type'] == 'http.response.start':
                status = message['status']
                state = scope.get('state') or {}
                if not state.get('refusal_declarations_drained'):
                    # covers: BAS-036
                    state['refusal_declarations_drained'] = True
                    declarations = state.pop('pending_refusals', [])
                    for declaration in declarations:
                        try:
                            await record_event(
                                'api.refusal.reported', http_status=status,
                                reason_code=declaration['reason_code'],
                                after={
                                    'command': declaration['command'],
                                    'body_ok': False,
                                    'monitor_source': declaration.get('monitor_source', 'error_response'),
                                },
                            )
                        except AuditPersistenceError:
                            from datetime import datetime
                            logger.critical(json.dumps({
                                'timestamp': datetime.now(UTC).isoformat(timespec='microseconds').replace('+00:00', 'Z'),
                                'event_kind': 'api.refusal.audit_persistence_failed',
                                'reason_code': declaration['reason_code'],
                                'request_id': request_id,
                            }, separators=(',', ':'), sort_keys=True))
                if status in (401, 403):
                    try:
                        await record_event(
                            'http.denied', http_status=status,
                            reason_code='HTTP_UNAUTHORIZED' if status == 401 else 'HTTP_FORBIDDEN',
                        )
                    except AuditPersistenceError:
                        # No denial is forwarded as successfully audited. The
                        # outer security-header middleware also wraps this 503.
                        replaced_response = True
                        cors = {
                            key.decode('latin-1'): value.decode('latin-1')
                            for key, value in message.get('headers', [])
                            if key.lower().startswith(b'access-control-') or key.lower() == b'vary'
                        }
                        cors['X-Security-Request-ID'] = request_id
                        response = JSONResponse(
                            {'detail': 'Security audit persistence unavailable'},
                            status_code=503, headers=cors,
                        )
                        await response(scope, receive, send)
                        return
                headers = [
                    (key, value) for key, value in message.get('headers', [])
                    if key.lower() != b'x-security-request-id'
                ]
                headers.append((b'x-security-request-id', request_id.encode('ascii')))
                message = {**message, 'headers': headers}
            await send(message)

        try:
            await self.app(scope, receive, audited_send)
        finally:
            current_security_scope.reset(context)
