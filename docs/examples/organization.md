from organization import Organization

# Create a new organization
organization = Organization("My Company", "https://mycompany.com")

# Add departments and sub-departments
organization.add_department("Sales", "Marketing and Sales Department")
organization.add_department("Engineering", "Software Engineering Department")
organization.add_department("Marketing and Sales Department", "Product Management")
organization.add_department("Marketing and Sales Department", "Sales Team")

# Get department hierarchy
print(organization.hierarchy)
