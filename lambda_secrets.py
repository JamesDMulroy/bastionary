from __future__ import annotations
from dataclasses import dataclass, field
from typing import Dict, List, Optional
import hashlib
import hmac


@dataclass
class SecretEntry:
    key: str
    value: str
    scope: str
    created_at_ms: int
    last_rotated_at_ms: int
    last_accessed_at_ms: int
    access_count: int = 0
    max_age_ms: int = 0
    enabled: bool = True


@dataclass
class SecretsRegistry:
    entries: Dict[str, SecretEntry] = field(default_factory=dict)


def create_registry() -> SecretsRegistry:
    return SecretsRegistry()


def put_secret(registry: SecretsRegistry, entry: SecretEntry) -> SecretsRegistry:
    registry.entries[entry.key] = entry
    return registry


def remove_secret(registry: SecretsRegistry, key: str) -> SecretsRegistry:
    if key in registry.entries:
        del registry.entries[key]
    return registry


def get_secret(registry: SecretsRegistry, key: str, now_ms: int) -> Optional[str]:
    entry = registry.entries.get(key)
    if entry is None:
        return None
    if not entry.enabled:
        return None
    entry.last_accessed_at_ms = now_ms
    entry.access_count += 1
    return entry.value


def rotate_secret(registry: SecretsRegistry, key: str, new_value: str, now_ms: int) -> bool:
    entry = registry.entries.get(key)
    if entry is None:
        return False
    entry.value = new_value
    entry.last_rotated_at_ms = now_ms
    return True


def set_enabled(registry: SecretsRegistry, key: str, enabled: bool) -> bool:
    entry = registry.entries.get(key)
    if entry is None:
        return False
    entry.enabled = enabled
    return True


def secrets_by_scope(registry: SecretsRegistry, scope: str) -> List[SecretEntry]:
    return [e for e in registry.entries.values() if e.scope == scope]


def age_ms(entry: SecretEntry, now_ms: int) -> int:
    return max(0, now_ms - entry.last_rotated_at_ms)


def expired_secrets(registry: SecretsRegistry, now_ms: int) -> List[SecretEntry]:
    out: List[SecretEntry] = []
    for e in registry.entries.values():
        if e.max_age_ms <= 0:
            continue
        if age_ms(e, now_ms) > e.max_age_ms:
            out.append(e)
    return out


def unused_secrets(registry: SecretsRegistry, cutoff_ms: int) -> List[SecretEntry]:
    return [e for e in registry.entries.values() if e.last_accessed_at_ms < cutoff_ms]


def fingerprint(value: str) -> str:
    digest = hashlib.sha256(value.encode('utf-8')).hexdigest()
    return digest[:16]


def constant_time_compare(a: str, b: str) -> bool:
    return hmac.compare_digest(a.encode('utf-8'), b.encode('utf-8'))


def redact(value: str, visible_prefix: int = 4) -> str:
    if len(value) <= visible_prefix:
        return '*' * len(value)
    return value[:visible_prefix] + '*' * (len(value) - visible_prefix)


def total_count(registry: SecretsRegistry) -> int:
    return len(registry.entries)


def enabled_count(registry: SecretsRegistry) -> int:
    return sum(1 for e in registry.entries.values() if e.enabled)


def list_keys(registry: SecretsRegistry) -> List[str]:
    return sorted(registry.entries.keys())


def to_safe_dict(registry: SecretsRegistry) -> Dict[str, Dict[str, object]]:
    out: Dict[str, Dict[str, object]] = {}
    for key, e in registry.entries.items():
        out[key] = {
            'scope': e.scope,
            'fingerprint': fingerprint(e.value),
            'created_at_ms': e.created_at_ms,
            'last_rotated_at_ms': e.last_rotated_at_ms,
            'access_count': e.access_count,
            'enabled': e.enabled,
        }
    return out
