from bastionary import ServiceManager

# Create a service manager with a custom service class
class MyService:
    def __init__(self, name):
        self.name = name

    def __call__(self):
        return f"Hello, {self.name}!"

# Create a service manager with the custom service
manager = ServiceManager()

# Register the service
manager.register_service('service2', MyService('John'))

# Get the service instance
service = manager.get_service('service2')
print(service())  # Output: Hello, John!
