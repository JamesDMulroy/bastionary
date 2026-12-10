from custom_domain import Domain

# Create a domain with a specific name and version
domain = Domain(name="mydomain", version="v1.0")

# Add multiple nodes with different properties
domain.add_node("node1", {"key1": "value1", "key2": "value2"})
domain.add_node("node2", {"key3": "value3", "key4": "value4"})

# Get node information
print(domain.get_node_info("node1"))
print(domain.get_node_info("node2"))
