import abac

# Define more complex policies
policy1 = abac.Policy()
policy1.add_principal("Bob", "admin")
policy1.add_role("admin", "write")
policy1.add_permission("write", "resource2")

policy2 = abac.Policy()
policy2.add_principal("Charlie", "moderator")
policy2.add_role("moderator", "write")
policy2.add_permission("write", "resource2")

# Define relationships between principals, roles, and permissions
policy1.add_relationship("admin", "write", "admin", "resource1")
policy1.add_relationship("admin", "write", "moderator", "resource2")

# Grant permission to Bob to access resource1
result1 = abac.check_policy("Bob", "read", "resource1")
print(result1)  # Output: True
result2 = abac.check_policy("Charlie", "write", "resource1")
print(result2)  # Output: False
