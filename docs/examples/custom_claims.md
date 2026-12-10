import numpy as np
from custom_claims import Claims, ClaimGroup

# Create a list of claims with different timestamps
claims = [
    Claims("Hello, world!", 1643723900),
    Claims("Foo bar!", 1643723901),
    Claims("Bar baz!", 1643723902)
]

# Create a claim group with the list of claims
claim_group = ClaimGroup(claims)

# Print the claim group as a string
print(claim_group.to_string())

# Print the sorted claims
print(claim_group.sorted_claims())
