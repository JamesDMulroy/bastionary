from bastion import email_sender

def test_email_sender():
    # Happy path: normal send
    es = email_sender.EmailSender()
    assert es.send("recipient@example.com", "This is a message.") == (200, b'This message sent successfully.')

    # Edge case 1: no recipient
    es = email_sender.EmailSender()
    assert es.send(None, "This is another message.") == (400, b"No recipient address given.")

    # Edge case 2: empty message
    es = email_sender.EmailSender()
    assert es.send("recipient@example.com", "") == (400, b"Message content is not provided.")
