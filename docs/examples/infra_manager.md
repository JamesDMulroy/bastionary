from infra_manager import Manager

# Create a new instance of the infrastructure manager with a configuration file
config = {'hosts': [
    {'name': 'worker-1', 'ip': '10.0.0.1'},
    {'name': 'worker-2', 'ip': '10.0.0.2'}
]}
manager = Manager(config)

# Add a new service with the name "database" and port "5432"
manager.add_service("database", 5432)

# Start the service
manager.start_service("database")
