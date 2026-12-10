from email_change import EmailChange

subject = "Hello, world!"
body = "This is a test email."
attachment = "attach.txt"

new_email = EmailChange(). \
    update_subject(subject, "New Subject") \
    .add_attachment(attachment, "text/plain") \
    .set_from("sender@example.com") \
    .set_to("recipient@example.com")
print(new_email.as_string())  # prints: email with updated subject and attachment
