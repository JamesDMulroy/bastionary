from compliance import Compliance

# Define custom compliance rules
rules = {
    'hello_world': {
        'pattern': 'Hello, \\w+!',
        'score': 5
    },
    'goodbye_world': {
        'pattern': 'Goodbye, \\w+!',
        'score': 3
    }
}

compliance = Compliance(rules)

# Check if a given string matches a custom rule
print(compliance.check('Hello, John!', 'hello_world'))  # Should print: 5
print(compliance.check('Goodbye, Jane!', 'goodbye_world'))  # Should print: 3
