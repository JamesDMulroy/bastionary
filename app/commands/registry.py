from collections.abc import Callable
from dataclasses import dataclass, field

from pydantic import BaseModel


@dataclass
class CommandDef:
    code: str
    handler: Callable
    params_model: type[BaseModel] | None = None
    auth_required: bool = True
    permissions: list[str] = field(default_factory=list)
    description: str = ''
    category: str = ''
    # When True the execute router passes the caller's IP as client_ip=...
    # (after params validation, so a client can never supply it).
    inject_client_ip: bool = False

class CommandRegistry:
    def __init__(self):
        self._commands: dict[str, CommandDef] = {}

    def register(self, code: str, handler, params_model=None, auth_required=True, permissions=None, description='', category='', inject_client_ip=False) -> None:
        self._commands[code] = CommandDef(
            code=code,
            handler=handler,
            params_model=params_model,
            auth_required=auth_required,
            permissions=permissions if permissions else [],
            description=description,
            category=category,
            inject_client_ip=inject_client_ip,
        )

    @property
    def count(self) -> int:
        return len(self._commands)

    def get(self, code: str) -> CommandDef | None:
        return self._commands.get(code)

    def list_commands(self) -> list[dict]:
        return [
            {
                'code': cmd.code,
                'description': cmd.description,
                'auth_required': cmd.auth_required,
                'permissions': cmd.permissions,
                'category': cmd.category,
                'params_schema': cmd.params_model.model_json_schema() if cmd.params_model else None
            }
            for cmd in self._commands.values()
        ]

    def categories(self) -> dict[str, list[str]]:
        categories = {}
        for code, cmd in self._commands.items():
            category = cmd.category
            if category not in categories:
                categories[category] = []
            categories[category].append(code)
        return categories

registry = CommandRegistry()

def command(code: str, params_model=None, auth_required=True, permissions=None, description='', category='') -> Callable[[Callable], Callable]:
    def decorator(handler):
        registry.register(
            code=code,
            handler=handler,
            params_model=params_model,
            auth_required=auth_required,
            permissions=permissions if permissions else [],
            description=description,
            category=category
        )
        return handler
    return decorator
