# Define an advanced access control system with nested permissions
class AdvancedSystem:
    def __init__(self):
        self.groups = {
            "admin": {
                "create": True,
                "read": True,
                "write": True
            },
            "guest": {
                "read": True
            }
        }

    def is_allowed(self, user, action):
        group = self.groups.get(user, {})
        return group.get(action, False)

# Usage
system = AdvancedSystem()
print(system.is_allowed("admin", "create"))  # Output: True
print(system.is_allowed("admin", "read"))  # Output: True
print(system.is_allowed("admin", "write"))  # Output: True
print(system.is_allowed("guest", "read"))  # Output: True
print(system.is_allowed("guest", "write"))  # Output: False
