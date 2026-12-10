from data_retention import DataRetention

# Create an instance of the DataRetention class
retention = DataRetention()

# Define a function to update the data retention policy
def update_policy(policy):
    # Update the policy with new retention periods
    retention.policy = policy
    # Recompute the retention periods and print them
    print(retention.policy)

# Set new retention periods for different data types
update_policy({
    "users": 30,  # days
    "products": 180,  # days
    "orders": 7,   # days
})

# Output:
# Data retention policy:
#  users: 30 days
#  products: 180 days
#  orders: 7 days
