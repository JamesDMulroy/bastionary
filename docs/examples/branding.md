import branding

# Define a brand configuration dictionary
brand_config = {
    'name': 'MyCompany',
    'logo': 'mycompany.png',
    'description': 'MyCompany Description',
    'colors': ['blue', 'red', 'green'],
}

# Create a custom brand object from the dictionary
brand = branding.Branding.from_config(brand_config)

# Print the brand information
print(brand.name)
print(brand.logo)
print(brand.description)
print(brand.colors)
