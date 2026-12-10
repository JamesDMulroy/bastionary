import session_alerts
import numpy as np

# Create a session with a custom logger
session = session_alerts.Session(logger=np.log)

# Set alert threshold to 0.5
session.set_threshold(0.5)

# Define a function to generate alerts
def generate_alerts(session, data):
    # Simulate some data
    data = np.random.rand(10, 10)
    
    # Trigger alerts on data
    for i in range(5):
        if session.trigger_alert(data[i], "High priority alert")
            print("Alert triggered!")

# Trigger 5 alerts
generate_alerts(session, None)
