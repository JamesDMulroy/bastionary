from subscription_lifecycle import SubscriptionLifecycle

class MyCallback:
    def __init__(self):
        self.count = 0

    def __call__(self, value):
        self.count += 1
        print(f"Received {value} (count: {self.count})")

# Create a subscription with a callback
subscription = SubscriptionLifecycle()
subscription.subscribe("my_topic", MyCallback())

# Send a message to the subscription
subscription.send("my_topic", "Hello, World!")

# Unsubscribe from the topic
subscription.unsubscribe("my_topic")

# Try to send a message to the unsubscribed topic
try:
    subscription.send("my_topic", "This will raise an exception")
except Exception as e:
    print(f"Error: {e}")
