import bastion
import datetime
import logging

# Create a backup schedule for multiple files with logging and rotation
backup = bastion.BackupScheduler()

# Add files to backup
backup.add_file('path/to/file1.txt')
backup.add_file('path/to/file2.txt')

# Set logging level and rotation
backup.set_log_level(logging.INFO)
backup.set_rotation('daily')

# Run the backup
backup.run()
