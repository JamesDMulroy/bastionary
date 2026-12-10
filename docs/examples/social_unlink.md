import social_unlink

# Define a more complex data structure
complex_data = [
    ["John", "Mary", "David", "Sarah"],
    ["Jane", "Alice", "Bob", "Tom"]
]

# Specify a specific separator and a custom delimiter
separator = "-"
delimiter = " and "

# Perform unlinking with these parameters
unlinked_complex_data = social_unlink.unlink_data(complex_data, separator="-", delimiter=" and ")
print(unlinked_complex_data)  # Output: [["John", "Mary and David"], ["Jane and Alice", "Bob and Tom"]]
