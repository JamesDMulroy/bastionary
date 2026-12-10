from email_service import EmailService, EmailAttachment

# Create an email message with attachment
service = EmailService('smtp.example.com', 'username', 'password')
service.set_sender_name('John Doe')
service.set_message('Hello, world!')

# Create an attachment
attachment = EmailAttachment('attachment.txt', 'example.txt', 'text/plain')
attachment.set_content('Hello, world!')
attachment.set_content_encoding('base64')

# Add the attachment to the email
service.add_attachment(attachment)

# Send the email
service.send_email('recipient@example.com')
