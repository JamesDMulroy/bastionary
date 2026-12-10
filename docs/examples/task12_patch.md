from task12_patch import task12

# Define a class with a method to be patched
class Calculator:
    def calculate(self, a, b):
        return a + b

# Create an instance of the class
calculator = Calculator()

# Patch the method
calculate_patched = task12.patch_method(calculator, 'calculate')

# Call the patched method
print(calculator.calculate_patched(2, 3))  # Output: 5
