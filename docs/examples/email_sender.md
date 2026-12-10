import email_sender

# Define custom subject and body
def send_custom_email():
    subject = "Test Email with Custom Subject"
    body = "Hello, this is a test email."
    email_sender.send(
        recipient="user@example.com",
        sender="sender@example.com",
        subject=subject,
        body=body
    )

# Call the function to send the email
send_custom_email()
