from bastion import tenant_lifecycle

# Create a new tenant with custom settings
tenant = tenant_lifecycle.Tenant(
    id='tenant1',
    settings={
        'max_users': 10,
        'max_requests': 50
    }
)

# Update the tenant's state
tenant.set_state('active')

# Get the tenant's current state and settings
print(tenant.get_state(), tenant.settings)
