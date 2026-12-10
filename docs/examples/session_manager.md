import session_manager

# Create a custom session manager with additional functionality
class CustomSessionManager(session_manager.Session):
    def save_custom_data(self, data):
        self.save('custom_data.json', data)

# Create a new custom session manager
custom_session = CustomSessionManager()

# Save custom data to the session
custom_session.save_custom_data({'key': 'value'})
