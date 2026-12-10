from bastion.role_hierarchy import RoleHierarchy

# Create a role hierarchy
hierarchy = RoleHierarchy()

# Add roles
hierarchy.add_role('CIO', 'CIO')
hierarchy.add_role('Manager', 'Manager', parent='CIO')
hierarchy.add_role('Director', 'Director', parent='Manager')
hierarchy.add_role('Employee', 'Employee', parent='Director')

# Print role hierarchy
print(hierarchy.dump())

# Get roles within a level
cio_roles = hierarchy.get_roles_in_level('CIO')
print('CIO Roles:', cio_roles)

# Get direct children of a role
director_children = hierarchy.get_direct_children('Director')
print('Director Children:', director_children)
