from encryption import AES, SHA256

# Create an instance of AES encryption/decryption module
aes = encryption.AES()

# Create an instance of SHA256 hashing module
sha256 = SHA256()

# Set key for AES encryption/decryption
key = "secret_key_123"
aes.set_key(key)

# Set hash function for AES encryption/decryption
hash_function = sha256.sha256

# Define a function to encrypt/decrypt and hash a message
def process_message(message):
    # Encrypt message using AES
    encrypted_message = aes.encrypt(message)

    # Hash encrypted message using SHA256
    hashed_message = hash_function(encrypted_message)

    return hashed_message

# Use the function to process a message
message = "Hello, World!"
hashed_message = process_message(message)

# Print the results
print(f"Hashed Message: {hashed_message}")
