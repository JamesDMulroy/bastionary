from config_manager import ConfigManager

# Create a configuration manager
config = ConfigManager('example.conf')

# Get a nested configuration section
section = config.get_section('database')
print(section.get_config())  # Print the database configuration

# Get a custom type configuration value
username = config.get_config('database', 'user')
print(username)  # Print the username value
