from user_metadata import MetadataStore

# Create a metadata store for a user with complex data
store = MetadataStore()

# Set some user information as JSON
store.set("user_info", {
    "name": "Jane Doe",
    "email": "jane@example.com",
    "address": {
        "street": "123 Main St",
        "city": "Anytown USA"
    }
})

# Get some user information as JSON
user_info = store.get("user_info")
print(user_info["name"])  # Output: Jane Doe
print(user_info["email"])  # Output: jane@example.com
print(user_info["address"]["street"])  # Output: 123 Main St
print(user_info["address"]["city"])  # Output: Anytown USA
