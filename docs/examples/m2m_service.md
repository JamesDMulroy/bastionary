from m2m_service import M2MSimpleService

# Create a service with custom settings
service = M2MSimpleService(
    name="My Service",
    port=8080,
    endpoint="/m2m",
    debug=True
)

# Define a custom request handler
def handle_request(request):
    return {"message": request.data}

# Set the custom handler for the service
service.set_request_handler(handle_request)

# Start the service
service.start()

# Send a request to the service with some data
service.send_request("Hello, World!")

# Get the response from the service
response = service.get_response()
print(response)
