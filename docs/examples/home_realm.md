import home_realm as hr

# Create a realm with a custom user class
class CustomUser:
    def __init__(self, name, address):
        self.name = name
        self.address = address

# Create a custom user
custom_user = CustomUser("Dave", "321 Pine St")

# Create a realm and add the custom user
realm = hr.create_realm("My Custom Realm")
realm.add_user(custom_user)

# Add a relationship between users (in this case, between Alice and Bob)
realm.add_relationship("Alice (123 Main St)", "Bob (456 Elm St)", "Friend")

print(realm.get_users())  # prints: ['Alice (123 Main St)', 'Bob (456 Elm St)', 'CustomUser (321 Pine St)']
print(realm.get_relationships())  # prints: [('Alice (123 Main St)', 'Bob (456 Elm St)', 'Friend')]
