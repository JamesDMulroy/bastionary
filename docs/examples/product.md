from bastion.product import Product

# Create a product with multiple variations
product = Product(
    name="Test Product",
    description="This is a test product",
    price=10.99,
    variations=[
        {"name": "Small", "price": 9.99},
        {"name": "Large", "price": 14.99}
    ]
)

# Get product details with variations
print(product.variations[0].price)  # Output: 9.99
