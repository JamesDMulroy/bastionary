from bastion import license_file

# Load multiple license files
licenses = [
    license_file.load('/path/to/license1.txt'),
    license_file.load('/path/to/license2.txt')
]

# Merge the licenses into a single object
merged_license = license_file.merge(licenses)

# Print the merged license content
print(merged_license.content)
