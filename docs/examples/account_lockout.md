from account_lockout import AccountLockout

class User:
    def __init__(self, account_number, username):
        self.account_number = account_number
        self.username = username

lockout = AccountLockout(max_lockout_time=3600)  # 1 hour lockout
user = User("1234567890", "john_doe")

lockout.add_user(user)
lockout.lockout_user(user.account_number, user.username)
