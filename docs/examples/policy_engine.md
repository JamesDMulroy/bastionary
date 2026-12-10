# Import the policy engine
from bastion.policy_engine import PolicyEngine

# Define a policy function that checks for both admin and manager roles
def is_admin_or_manager(user_id):
    return user_id in [1, 2]

# Define another policy function that checks for a custom attribute
def has_custom_attribute(user_id):
    return user_id == 3

# Create a policy engine with multiple policies
engine = PolicyEngine(policies=[is_admin_or_manager, has_custom_attribute])

# Check if user 1 is authorized as admin or manager
print(engine.is_authorized(user_id=1))  # Output: True
print(engine.is_authorized(user_id=2))  # Output: True
print(engine.is_authorized(user_id=3))  # Output: True
print(engine.is_authorized(user_id=4))  # Output: False
