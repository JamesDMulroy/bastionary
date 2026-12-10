import datetime
from username_cooldown import username_cooldown

# Define a dictionary with multiple usernames and cooldowns
cooldowns = {
    'example_user': 30,  # 30 seconds
    'admin_user': 1  # 1 second
}

# Update cooldowns with current time
for username, time in cooldowns.items():
    cooldowns[username] = datetime.datetime.now() + datetime.timedelta(seconds=time)

# Get current cooldown time for a given username
print(username_cooldown.get_cooldown_time('example_user'))
