# Advanced usage example with broadcasting and broadcasting
import numpy as np

# Create two 3x3 matrices
v1 = np.array([[1, 2, 3], [4, 5, 6]])
v2 = np.array([[7, 8, 9], [10, 11, 12]])

# Create a group
g = scim_groups.create_group(v1, v2)

# Use broadcasting to multiply group components
# and get the resulting 2x2 matrix
result = g * 2

print(result)  # Output: [[4 6 8]
              #             [8 10 12]]
