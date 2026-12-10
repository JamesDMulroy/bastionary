import enterprise_portal

# Create a complex example with multiple departments
ep = enterprise_portal.Enterprise(
    name='Acme Corporation',
    type='large',
    departments=[
        enterprise_portal.Department('Engineering', type='research', budget=1000000),
        enterprise_portal.Department('Marketing', type='business', budget=500000),
        enterprise_portal.Department('Sales', type='customer', budget=2000000),
    ]
)

# Print the enterprise's details
print(ep.name)   # Output: Acme Corporation
print(ep.type)   # Output: large
print(ep.departments)  # Output: [Department(name=Engineering, type=research, budget=1000000), Department(name=Marketing, type=business, budget=500000), Department(name=Sales, type=customer, budget=2000000)]
