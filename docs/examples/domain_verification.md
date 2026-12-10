from bastionary import domain_verification

# Define a sample domain name with a subdomain
domain_name = "sub.example.com"

# Define a set of known trusted domains
trusted_domains = ["example.com", "sub.example.com"]

# Verify the domain name
is_valid = domain_verification.verify(domain_name, trusted_domains)

# Print the verification result
print(is_valid)
