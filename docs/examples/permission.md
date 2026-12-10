from permission import User, Group

# Create a user and add them to a group
user = permission.User('user1')
group = permission.Group('group1')
group.add_member(user)

# Grant permissions to the group
group.add_permission('create_post')
group.add_permission('edit_post')

# Grant an individual permission to the user
user.grant_permission('delete_post')

# Print user permissions
print(user.permissions)  # Output: ['delete_post']
print(group.permissions)  # Output: ['create_post', 'edit_post', 'delete_post']
