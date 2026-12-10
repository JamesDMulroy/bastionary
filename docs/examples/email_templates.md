from email_templates import email_builder

# Create a more complex email template with variables and a table
template = email_builder.create(
    "Dear {customer_name},",
    "You have a new order for {product_name} at {order_date}.",
    "Order Details:",
    "| Product | Quantity | Price |",
    "| --- | --- | --- |",
    "| {product_name} | {quantity} | {price} |"
)

order = {
    "customer_name": "Jane Doe",
    "product_name": "Widget 123",
    "quantity": 5,
    "price": 10.99,
    "order_date": "2022-01-01"
}

print(template.render(**order))
# Output:
# Dear Jane Doe,
# You have a new order for Widget 123 at 2022-01-01.
# Order Details:
# | Product | Quantity | Price |
# | Widget 123 | 5 | 10.99 |
