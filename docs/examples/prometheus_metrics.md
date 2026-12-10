import prometheus_metrics
import time

# Create a Prometheus client
client = prometheus_metrics.Prometheus()

# Register metrics with labels
client.register_metric('requests_total', initial_value=0, labels={'method': 'GET', 'path': '/users'})
client.register_metric('response_time', initial_value=0, labels={'method': 'GET', 'path': '/users'})

# Simulate requests
for i in range(10):
    start_time = time.time()
    client.labels('requests_total', 'method', 'GET', 'path', '/users').inc(1)
    time.sleep(0.1)
    client.labels('response_time', 'method', 'GET', 'path', '/users').set(time.time() - start_time)

# Get values
print(client.get_metric_value('requests_total', labels=['method', 'GET', 'path', '/users']))
print(client.get_metric_value('response_time', labels=['method', 'GET', 'path', '/users']))
