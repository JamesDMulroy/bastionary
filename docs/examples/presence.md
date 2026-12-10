from presence import Presence, PresenceConfig
import time

# Define a custom presence config
cfg = PresenceConfig()
cfg.set_log_level('INFO')
cfg.set_log_file('presence.log')

# Create a new presence instance with the custom config
pr = Presence(cfg)

# Simulate some user activity
for i in range(10):
    pr.add({"username": "Alice", "ip": "192.168.0.1", "type": "online"})
    time.sleep(1)
    pr.add({"username": "Bob", "ip": "192.168.0.2", "type": "offline"})
    time.sleep(1)

# Print the current presence
print(pr.get())
