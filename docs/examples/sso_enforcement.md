import sso_enforcement

# Create a more complex SSO enforcement policy with multiple rules
sso = sso_enforcement.SSOEnforcement(
    rules=[{
        "pattern": "https://example.com/*",
        "action": "redirect",
        "params": {
            "url": "https://other.com"
        }
    },
    {
        "pattern": "https://example.com/api/*",
        "action": "deny"
    }
])

# Enforce the policy on a request
sso.enforce("https://example.com/path/to/resource")
