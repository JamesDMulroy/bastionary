from trial_reminders import TrialReminder

# Create a list of users and their trial reminders
users = ["John Doe", "Jane Doe", "Bob Smith"]
start_dates = ["2024-03-01", "2024-03-15", "2024-04-01"]
end_dates = ["2024-03-31", "2024-04-15", "2024-05-01"]

# Create trial reminders for each user
for user, start_date, end_date in zip(users, start_dates, end_dates):
    trial_reminders.create_trial_reminder(user, start_date, end_date)

# Print the reminders for each user
for user in users:
    print(trial_reminders.get_trial_reminders(user))
