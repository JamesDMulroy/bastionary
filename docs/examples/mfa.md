from mfa import MFA

# create a dataset with some complex data (e.g., images)
from sklearn.datasets import make_classification
X, y = make_classification(n_classes=10, n_samples=100, n_features=100, n_informative=10)

# create an mfa object with a custom kernel
mfa = MFA(kernel='rbf')

# fit the model with custom parameters
mfa.fit(X, y, verbose=0)

# transform the data with custom parameters
transformed = mfa.transform(X, n_jobs=-1)
