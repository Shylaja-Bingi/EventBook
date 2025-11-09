import smtplib
from email.message import EmailMessage

def send_ticket_email(to_email, subject, body, pdf_path=None):
    msg = EmailMessage()
    msg["Subject"] = subject
    msg["From"] = "eventbooktesting@gmail.com"
    msg["To"] = to_email
    msg.set_content(body)

    # attach only if pdf_path provided
    if pdf_path:
        with open(pdf_path, "rb") as f:
            pdf_data = f.read()
            msg.add_attachment(pdf_data, maintype="application", subtype="pdf", filename=pdf_path.split("/")[-1])

    with smtplib.SMTP_SSL("smtp.gmail.com", 465) as smtp:
        smtp.login("eventbooktesting@gmail.com", "yegr aioh dpbv hvyk")
        smtp.send_message(msg)
