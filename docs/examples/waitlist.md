from waitlist import Waitlist, ConditionalWaitlist, CallbackWaitlist

# Create a conditional waitlist with a callback function
def on_available(entry):
    print(f"Available {entry.name}!")

cond_waitlist = ConditionalWaitlist(callback=on_available)

# Create a callback waitlist with multiple callbacks
def on_available(entry):
    print(f"Available {entry.name}!")

def on_remove(entry):
    print(f"Removed {entry.name}!")

cb_waitlist = CallbackWaitlist(callbacks=[on_available, on_remove])

# Add entry to the conditional waitlist
entry = WaitlistEntry("John Doe")
cond_waitlist.add(entry)

# Add entry to the callback waitlist
cb_waitlist.add(entry)

# Remove entry when available
cond_waitlist.remove("John Doe")
cb_waitlist.remove("John Doe")
