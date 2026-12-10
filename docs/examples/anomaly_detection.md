from anomaly_detection import Detector

# Create a simple detector with a normal distribution
detector = Detector()

# Create some normal data points
X_normal = np.random.normal(loc=0, scale=1, size=(100, 3))

# Create some anomalous data points
X_anomalous = np.random.normal(loc=1, scale=10, size=(100, 3))

# Detect anomalies
scores = detector.fit(X_normal)
anomalies = detector.score(X_anomalous)

# Print results
print(anomalies)
