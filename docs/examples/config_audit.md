# Import the config_audit module
from bastion import config_audit

# Define an audit logger with custom logging level and rotation policy
audit_logger = config_audit.AuditLogger(
    name="custom_audit",
    logging_level=config_audit.LogLevel.INFO,
    rotation_policy=config_audit.AuditFileRotationPolicy(max_files=3, max_size_mb=10)
)

# Set up a custom data collector to log additional data
data_collector = config_audit.DataCollector(
    collector_name="custom_data",
    data_source="http://example.com/data-source"
)

# Add a new entry with custom data
audit_logger.add_entry("User accessed resource", {"username": "john", "resource_id": "123"}, data_collector.collect_data())

# Print audit log entries
print(audit_logger.entries)
