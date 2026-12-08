
import smtplib

from email.message import EmailMessage

from app.core.config import settings


def send_verification_email(email: str, otp: str) -> None:

    message = EmailMessage()

    message["Subject"] = "Verify your Bla Bike account"
    message["From"] = (
        f"{settings.SMTP_FROM_NAME} "
        f"<{settings.SMTP_FROM_EMAIL}>"
    )
    message["To"] = email

    message.set_content(
        f"""
Hello,

Welcome to BlaBike!

Your email verification OTP is:

{otp}

This OTP expires in 5 minutes.

If you did not request this verification,
please ignore this email.

Regards,
Bla Bike Team
"""
    )

    with smtplib.SMTP(
        settings.SMTP_HOST,
        settings.SMTP_PORT,
        timeout=15
    ) as server:

        server.starttls()

        server.login(
            settings.SMTP_USERNAME,
            settings.SMTP_PASSWORD
        )

        server.send_message(message)
