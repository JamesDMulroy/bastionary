import trusted_devices

# Create a dictionary with device information
devices = {
    'dev1': {'ip': '10.0.0.1', 'port': 8080, 'type': 'server'},
    'dev2': {'ip': '10.0.0.2', 'port': 8081, 'type': 'client'},
    'dev3': {'ip': '10.0.0.3', 'port': 8082, 'type': 'server'}
}

# Use the trusted_devices module to filter and sort devices
filtered_devices = trusted_devices.filter_devices(devices, type='server')
sorted_devices = trusted_devices.sort_devices(filtered_devices)

# Print the sorted list of devices
print(sorted_devices)
