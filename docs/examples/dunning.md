from dunning import DunningModel

# Define a more complex model with a custom loss function
class CustomModel(DunningModel):
    def loss(self, data, target):
        return np.mean((data - target) ** 2)

# Create an instance of the custom model
model = CustomModel()

# Fit the model with a larger dataset
data = [[1, 2, 3], [4, 5, 6], [7, 8, 9], [10, 11, 12]]
model.fit(data)

# Predict a new data point
print(model.predict([13, 14, 15]))  # 16.0
