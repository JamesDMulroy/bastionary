import email_otp
from email_otp import MIMEMultipart

def send_email_with_attachment():
    msg = email_otp.Message(
        email_otp.From("sender@example.com"),
        "Hello, world!"
    ).build()
    
    mime = MIMEMultipart()
    mime.attach("Hello, world!", "text/plain")
    
    attachment = email_otp.Attachment("path/to/attachment.txt")
    mime.attach(attachment)
    
    email_otp.send(msg, "recipient@example.com")
