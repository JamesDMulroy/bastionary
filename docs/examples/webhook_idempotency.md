import webhook_idempotency

# Define a simple function to generate a unique id
def unique_id():
    return "12345"

# Create a new hook with idempotent properties
hook = webhook_idempotency.Webhook("my_hook", unique_id())

# Send a request with a given key
hook.send("key=12345")
print(hook.response)

# Idempotent property checks
print(hook.idempotent_property)
