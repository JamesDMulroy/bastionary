import numpy as np
from guest_conversion import GuestConversion

# Create an array of guest coordinates
coords = np.array([[10, 20, 30], [40, 50, 60]])

# Create a GuestConversion instance with a custom transformation matrix
transformation_matrix = np.array([[1, 0, 0], [0, 1, 0], [0, 0, 1]])
guest_converter = GuestConversion(transformation_matrix)

# Convert to guest coordinates
guest_coords = guest_converter.to_guest(coords)

print(guest_coords)
