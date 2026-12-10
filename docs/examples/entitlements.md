from bastion.entitlements import Entitlement, Category, Dependency

premium_membership = Entitlement(
    name="Premium Membership",
    description="Special perks and benefits",
    categories=[
        Category(name="Benefits", description="Exclusive rewards and discounts"),
        Category(name="Perks", description="Early access to new features")
    ],
    dependencies=[
        Dependency(name="Basic Membership", entitlement_id="basic_membership_id")
    ]
)

print(premium_membership.categories)  # Output: ["Benefits", "Perks"]
print(premium_membership.dependencies)  # Output: ["Basic Membership"]
