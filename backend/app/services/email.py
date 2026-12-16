import smtplib
import ssl
from email.message import EmailMessage

from ..config import settings


def send_mail(to, subject, content, key):
    mail = EmailMessage()
    mail["Subject"] = subject
    mail["From"] = "sales@example.test"
    mail["To"] = to
    mail["Message-ID"] = f"<{key}@example.test>"
    mail.set_content(content)
    with smtplib.SMTP(settings.smtp_host, settings.smtp_port, timeout=10) as smtp:
        if settings.smtp_tls:
            smtp.starttls(context=ssl.create_default_context())
        if settings.smtp_username:
            smtp.login(settings.smtp_username, settings.smtp_password)
        smtp.send_message(mail)
