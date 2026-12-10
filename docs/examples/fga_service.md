from fga_service import FgaService

# Create an instance of the FgaService class with custom settings
service = FgaService('localhost:8080', 
                   batch_size=100, 
                   timeout=300)

# Get a list of features with associated metadata
features = service.get_features(with_metadata=True)

# Use the features to train a model
model = curso.train_model(features)

# Save the model to a file
model.save('my_model.json')
