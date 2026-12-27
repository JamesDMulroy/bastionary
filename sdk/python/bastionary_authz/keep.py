"""Keep client for storage, sync, search and presence; for live updates open a WebSocket to /api/keep/v1/realtime and send {"action": "auth", "token": ...} as the first frame."""

import json
import urllib.parse

from .client import BastionaryClient, BastionaryError


class KeepClient(BastionaryClient):
    """Call Bastionary Keep endpoints."""

    def __init__(self, base_url, *, api_key=None, token=None, timeout=10.0,
                 transport=None, tenant=None):
        super().__init__(base_url, api_key=api_key, token=token,
                         timeout=timeout, transport=transport)
        self.tenant = tenant

    @staticmethod
    def _segment(name):
        if not isinstance(name, str) or not name or "/" in name or name in (".", ".."):
            raise ValueError("invalid path segment")
        return urllib.parse.quote(name, safe="")

    @classmethod
    def _key(cls, key):
        if not isinstance(key, str):
            raise ValueError("invalid key")
        return "/".join(cls._segment(part) for part in key.split("/"))

    def _keep(self, method, path, *, query=None, body=None, content_type=None,
              raw=False, tenant=True):
        url = self.base_url + "/api/keep/v1" + path
        pairs = [(key, value) for key, value in (query or {}).items()
                 if value is not None]
        if tenant and self.tenant is not None:
            pairs.append(("tenant", self.tenant))
        if pairs:
            url += "?" + urllib.parse.urlencode(pairs)
        headers = {"Accept": "application/json"}
        if self.api_key is not None:
            headers["X-API-Key"] = self.api_key
        elif self.token is not None:
            headers["Authorization"] = f"Bearer {self.token}"
        if isinstance(body, (dict, list)):
            body = json.dumps(body).encode("utf-8")
            headers["Content-Type"] = "application/json"
        elif isinstance(body, (bytes, bytearray)):
            body = bytes(body)
            headers["Content-Type"] = content_type or "application/octet-stream"
        status, response_body = self.transport(method, url, headers, body)
        try:
            response = json.loads(response_body.decode("utf-8")) if response_body else {}
        except (UnicodeDecodeError, json.JSONDecodeError):
            if 200 <= status < 300 and not raw:
                raise BastionaryError(status, "bad_response", "response was not JSON")
            response = {}
        if 200 <= status < 300:
            return response_body if raw else response
        if isinstance(response, dict) and isinstance(response.get("error"), str):
            raise BastionaryError(status, response["error"],
                                  response.get("message") or "request failed")
        detail = response.get("detail") if isinstance(response, dict) else None
        if isinstance(detail, list):
            raise BastionaryError(status, "validation_error", "request failed", detail)
        if isinstance(detail, str):
            raise BastionaryError(status, f"http_{status}", detail)
        raise BastionaryError(status, f"http_{status}", "request failed")

    def put_object(self, bucket, key, data, content_type=None):
        """Store bytes under a storage key."""
        if not isinstance(data, (bytes, bytearray)):
            raise TypeError("data must be bytes or bytearray")
        return self._keep("PUT", f"/storage/{self._segment(bucket)}/{self._key(key)}",
                          body=data, content_type=content_type)

    def get_object(self, bucket, key):
        """Retrieve bytes from a storage key."""
        return self._keep("GET", f"/storage/{self._segment(bucket)}/{self._key(key)}", raw=True)

    def delete_object(self, bucket, key):
        """Delete a storage key."""
        self._keep("DELETE", f"/storage/{self._segment(bucket)}/{self._key(key)}")

    def list_keys(self, bucket, prefix=None, limit=None, cursor=None):
        """List objects in a bucket."""
        return self._keep("GET", f"/storage/{self._segment(bucket)}",
                          query={"prefix": prefix, "limit": limit, "cursor": cursor})

    def usage(self):
        """Return storage usage for the tenant."""
        return self._keep("GET", "/storage")

    def push(self, app, client_id, deltas):
        """Push sync deltas for an application."""
        return self._keep("POST", f"/sync/{self._segment(app)}/delta",
                          body={"client_id": client_id, "deltas": list(deltas)})

    def pull(self, app, cursor=0, limit=None):
        """Pull sync deltas for an application."""
        return self._keep("GET", f"/sync/{self._segment(app)}/since",
                          query={"cursor": cursor, "limit": limit})

    def state(self, app, entity_id=None, after=None, limit=None):
        """Read sync state for an application, one page at a time."""
        return self._keep("GET", f"/sync/{self._segment(app)}/state",
                          query={"entity_id": entity_id, "after": after, "limit": limit})

    def index(self, app, doc_id, doc):
        """Index a search document."""
        return self._keep("PUT", f"/search/{self._segment(app)}/{self._segment(doc_id)}",
                          body=doc)

    def unindex(self, app, doc_id):
        """Remove a search document from the index."""
        self._keep("DELETE", f"/search/{self._segment(app)}/{self._segment(doc_id)}")

    def search(self, app, q, limit=None):
        """Search indexed documents for an application."""
        return self._keep("GET", f"/search/{self._segment(app)}",
                          query={"q": q, "limit": limit})

    def presence(self):
        """Return current presence for the tenant."""
        return self._keep("GET", "/realtime/presence")

    def share(self, kind, name, user_id, relation):
        """Share an owner resource with a user."""
        return self._keep("POST", "/shares", body={
            "kind": kind, "name": name, "user_id": user_id, "relation": relation
        }, tenant=False)

    def unshare(self, kind, name, user_id, relation=None):
        """Remove an owner's resource share from a user; every level if relation is None."""
        return self._keep("DELETE", "/shares", query={
            "kind": kind, "name": name, "user_id": user_id, "relation": relation
        }, tenant=False)

    def shares(self, cursor=None, limit=None):
        """List shares in the owner's space."""
        return self._keep("GET", "/shares", query={
            "cursor": cursor, "limit": limit
        }, tenant=False)
