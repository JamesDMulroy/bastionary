from __future__ import annotations

import importlib
import inspect
from typing import Any


def _is_public(name: str) -> bool:
    return not name.startswith("_")


def _summarize_collection_state(module: Any) -> dict[str, int]:
    state: dict[str, int] = {}
    for name, value in vars(module).items():
        if not name.isupper():
            continue
        if isinstance(value, (dict, list, set, tuple)):
            state[name.lower()] = len(value)
    return state


async def _call_status_hook(module: Any) -> tuple[str | None, Any]:
    hook_names = (
        "get_status",
        "status",
        "service_status",
        "health",
        "healthcheck",
    )
    for hook_name in hook_names:
        hook = getattr(module, hook_name, None)
        if not callable(hook):
            continue

        signature = inspect.signature(hook)
        required_params = [
            param
            for param in signature.parameters.values()
            if param.default is inspect._empty
            and param.kind
            not in (inspect.Parameter.VAR_POSITIONAL, inspect.Parameter.VAR_KEYWORD)
        ]
        if required_params:
            continue

        result = hook()
        if inspect.isawaitable(result):
            result = await result
        return hook_name, result

    return None, None


async def build_service_status_payload(service_name: str) -> dict[str, Any]:
    module = importlib.import_module(f"services.{service_name}")
    public_members = {
        name: value for name, value in vars(module).items() if _is_public(name)
    }
    status_hook, hook_result = await _call_status_hook(module)

    payload: dict[str, Any] = {
        "ok": True,
        "service": service_name,
        "module": module.__name__,
        "module_loaded": True,
        "public_symbol_count": len(public_members),
        "public_function_count": sum(
            1 for value in public_members.values() if inspect.isroutine(value)
        ),
        "public_class_count": sum(
            1 for value in public_members.values() if inspect.isclass(value)
        ),
    }

    collection_state = _summarize_collection_state(module)
    if collection_state:
        payload["collection_sizes"] = collection_state

    if status_hook is not None:
        payload["status_hook"] = status_hook
        if isinstance(hook_result, dict):
            payload["details"] = hook_result
        elif hook_result is not None:
            payload["details"] = {"value": hook_result}

    return payload
