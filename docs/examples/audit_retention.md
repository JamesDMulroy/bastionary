from ast import parse as parse_ast
from audit_retention import Auditor

# Create an auditor with custom rules
auditor = Auditor(rules=[
    {"name": "addition", "function": "add", "args": ["x", "y"]},
    {"name": "subtraction", "function": "sub", "args": ["x", "y"]}
])

# Define functions to be audited
def add(x, y):
    return x + y

def sub(x, y):
    return x - y

print(audit_function("add", add(5, 5))) # Output: 10
print(audit_function("sub", sub(5, 2))) # Output: 3
