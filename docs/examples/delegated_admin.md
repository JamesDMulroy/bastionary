from bastion import delegated_admin

class MyModelWithFeatures:
    def __init__(self, feature_columns):
        self.feature_columns = feature_columns

    def predict(self, features):
        return self.model.predict(features)

    @classmethod
    def train(cls, data):
        model = cls(features=data.columns)
        model.model = trained_model  # Assume 'trained_model' is defined elsewhere
        return model

    def get_features(self):
        return self.feature_columns

# Usage:
model = MyModelWithFeatures.train(data)
features = model.get_features()
predictions = model.predict([1, 2, 3])
