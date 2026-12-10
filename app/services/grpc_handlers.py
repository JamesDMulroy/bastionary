"""Bastionary gRPC handlers (scaffold). Pure-Python, no _pb2 dependency."""

import asyncio
import time
import uuid
import logging

logger = logging.getLogger('bastion.grpc.handlers')

class BastionHandlers:
    def __init__(self):
        self._users = [{'id':'u-1','email':'a@example.com','username':'alice','is_active':True,'tenant_id':'t-acme'},
                       {'id':'u-2','email':'b@example.com','username':'bob','is_active':True,'tenant_id':'t-init'}]
        self._audit = []

    async def auth_check(self, req: dict) -> dict:
        token = (req or {}).get('token') or ''
        if not token:
            return {'ok': False, 'user_id':'', 'reason':'missing token'}
        if token.startswith('demo-'):
            return {'ok': True, 'user_id': token[5:] or 'u-1', 'reason':'ok'}
        return {'ok': False, 'user_id':'', 'reason':'invalid token'}

    async def audit_append(self, req: dict) -> dict:
        entry_id = uuid.uuid4().hex
        ts = time.time()
        self._audit.append({'entry_id':entry_id,'actor':(req or {}).get('actor',''),'action':(req or {}).get('action',''),'target':(req or {}).get('target',''),'meta':(req or {}).get('meta',{}),'ts':ts})
        return {'entry_id':entry_id, 'ts':ts}

    async def list_users(self, req: dict) -> dict:
        req = req or {}
        limit = int(req.get('limit') or 50)
        tenant_id = req.get('tenant_id') or ''
        filtered = [u for u in self._users if (not tenant_id) or u.get('tenant_id') == tenant_id]
        return {'users': filtered[:limit], 'total': len(filtered)}

    async def subscribe_events(self, req: dict):
        topic = (req or {}).get('topic') or 'audit'
        for i in range(3):
            yield {'type': topic, 'ts': time.time(), 'payload': {'i': str(i)}}
            await asyncio.sleep(0.01)

HANDLERS = BastionHandlers()
