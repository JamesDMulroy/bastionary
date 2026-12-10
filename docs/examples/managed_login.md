from managed_login import User, Group

# Create users and groups
user = User(username="admin", password="root", group="system-admins")
group = Group("system-admins")
group.add_user(user)

# Try to login with different privileges
try:
    user.login()
except AlreadyLoggedInException:
    print("You are already logged in as a system-admin!")
    
try:
    user.login(group="readers")
except AlreadyLoggedInException:
    print("You are already logged in as a reader!")
