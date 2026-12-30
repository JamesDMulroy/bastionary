"""Small client for Bastionary's access API."""

import json
import urllib.error
import urllib.parse
import urllib.request


class BastionaryError(Exception):
    """An API response represented as an exception."""

    def __init__(self, status, code, message, errors=None):
        self.status = status
        self.code = code
        self.message = message
        self.errors = list(errors or [])
        super().__init__(f"{status} {code}: {message}")


def _text(value, fallback):
    """Use value as a message only when it is a non-empty string."""
    return value if isinstance(value, str) and value else fallback


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    """Refuse redirects so a key or token is never sent to another address."""

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


class BastionaryClient:
    """Call Bastionary access and relationship-management endpoints."""

    def __init__(self, base_url, *, api_key=None, token=None, timeout=10.0,
                 transport=None):
        if not base_url.startswith(("http://", "https://")):
            raise ValueError("base_url must use http:// or https://")
        if api_key is not None and token is not None:
            raise ValueError("api_key and token are mutually exclusive")
        self.base_url = base_url.rstrip("/")
        self.api_key = api_key
        self.token = token
        self.timeout = timeout
        self._opener = urllib.request.build_opener(_NoRedirect)
        self.transport = transport or self._default_transport

    def _default_transport(self, method, url, headers, body):
        request = urllib.request.Request(url, data=body, headers=headers,
                                         method=method)
        try:
            with self._opener.open(request, timeout=self.timeout) as response:
                return response.status, response.read()
        except urllib.error.HTTPError as error:
            return error.code, error.read()
        except TimeoutError as error:
            raise BastionaryError(0, "timeout", "request timed out") from error
        except (urllib.error.URLError, OSError) as error:
            reason = getattr(error, "reason", None)
            if isinstance(reason, TimeoutError):
                raise BastionaryError(0, "timeout", "request timed out") from error
            raise BastionaryError(0, "network_error",
                                  "could not reach the server") from error

    def _call(self, method, path, payload=None):
        headers = {"Content-Type": "application/json", "Accept": "application/json"}
        if self.api_key is not None:
            headers["X-API-Key"] = self.api_key
        elif self.token is not None:
            headers["Authorization"] = f"Bearer {self.token}"
        body = None if payload is None else json.dumps(payload).encode("utf-8")
        status, raw = self.transport(method, self.base_url + "/api" + path,
                                     headers, body)
        try:
            response = json.loads(raw.decode("utf-8")) if raw else {}
        except (UnicodeDecodeError, json.JSONDecodeError):
            raise BastionaryError(status, "bad_response", "response was not JSON")
        ok = response.get("ok") if isinstance(response, dict) else None
        if 200 <= status < 300 and ok is True:
            return response.get("data")
        if 200 <= status < 300 and ok is not False:
            return response
        if isinstance(response, dict) and response.get("ok") is False:
            error = response.get("error") or {}
            if not isinstance(error, dict):
                error = {}
            raise BastionaryError(status, _text(error.get("code"), f"http_{status}"),
                                  _text(error.get("message"), "request failed"))
        if isinstance(response, dict) and "errors" in response:
            errors = response["errors"]
            raise BastionaryError(status, "validation_error",
                                  _text(response.get("detail"), "request failed"),
                                  errors if isinstance(errors, list) else [])
        if isinstance(response, dict) and isinstance(response.get("detail"), list):
            raise BastionaryError(status, "validation_error", "request failed",
                                  response["detail"])
        if isinstance(response, dict) and "detail" in response:
            raise BastionaryError(status, f"http_{status}",
                                  _text(response["detail"], "request failed"))
        raise BastionaryError(status, f"http_{status}", "request failed")

    def check(self, subject, action, resource, *, namespace="default",
              context=None, context_tuples=None):
        payload = {"subject": subject, "action": action, "resource": resource,
                   "namespace": namespace, "context": context,
                   "context_tuples": context_tuples}
        return self._call("POST", "/authz/v1/check",
                          {key: value for key, value in payload.items() if value is not None})

    def batch_check(self, checks):
        return self._call("POST", "/authz/v1/batch-check", {"checks": checks})

    def list_objects(self, subject, relation, object_type, *, namespace="default",
                     limit=100):
        data = self._call("POST", "/authz/v1/list-objects", {
            "subject": subject, "relation": relation, "object_type": object_type,
            "namespace": namespace, "limit": limit})
        return data["objects"]

    def write_tuple(self, object_type, object_id, relation, subject_type, subject_id,
                    *, namespace="default", subject_relation=None, starts_at=None,
                    expires_at=None):
        payload = {"object_type": object_type, "object_id": object_id,
                   "relation": relation, "subject_type": subject_type,
                   "subject_id": subject_id, "namespace": namespace,
                   "subject_relation": subject_relation,
                   "starts_at": starts_at.isoformat() if starts_at is not None else None,
                   "expires_at": expires_at.isoformat() if expires_at is not None else None}
        return self._call("POST", "/fga/write",
                          {key: value for key, value in payload.items() if value is not None})

    def delete_tuple(self, object_type, object_id, relation, subject_type, subject_id,
                     *, namespace="default", subject_relation=None):
        payload = {"object_type": object_type, "object_id": object_id,
                   "relation": relation, "subject_type": subject_type,
                   "subject_id": subject_id, "namespace": namespace,
                   "subject_relation": subject_relation}
        return self._call("POST", "/fga/delete",
                          {key: value for key, value in payload.items() if value is not None})

    def read_tuples(self, *, namespace="default", object_type=None, object_id=None,
                    relation=None, subject_type=None, subject_id=None, limit=100,
                    cursor=None, include_inactive=False):
        payload = {"namespace": namespace, "object_type": object_type,
                   "object_id": object_id, "relation": relation,
                   "subject_type": subject_type, "subject_id": subject_id,
                   "limit": limit, "cursor": cursor,
                   "include_inactive": include_inactive}
        return self._call("POST", "/fga/read",
                          {key: value for key, value in payload.items() if value is not None})

    def get_model(self, *, namespace="default"):
        query = urllib.parse.urlencode({"namespace": namespace})
        return self._call("GET", "/fga/model?" + query)

    def put_model(self, dsl, *, namespace="default", notes=None):
        payload = {"dsl": dsl, "namespace": namespace, "notes": notes}
        return self._call("PUT", "/fga/model",
                          {key: value for key, value in payload.items() if value is not None})

    def validate_model(self, dsl):
        return self._call("POST", "/fga/model/validate", {"dsl": dsl})
