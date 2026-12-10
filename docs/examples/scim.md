from scim import Scim

# Create a Scim object with custom configuration
scim = Scim(
    db_url="http://localhost:8000",
    auth_token="secret_token"
)

# Create a new item with custom attributes
item = scim.new_item(
    name="My Awesome Item",
    description="This is an example item.",
    tags=["example", "tag"]
)

# Get the item's metadata
print(scim.get_item(item.id).metadata)

# Get all items in the database
items = scim.get_items()
for item in items:
    print(item.name)

# Delete the item
scim.delete_item(item)
