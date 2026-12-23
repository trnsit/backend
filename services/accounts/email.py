import asyncio
import smtplib

from email.message import EmailMessage

from .config import settings

def _send_smtp_email(to_email: str, subject: str, body: str) -> None:
    msg = EmailMessage()

    msg['Subject'] = subject
    msg['From'] = settings.smtp_from or settings.smtp_user or 'noreply@transit.local'
    msg['To'] = to_email

    msg.set_content(body)

    with smtplib.SMTP(settings.smtp_host, settings.smtp_port) as server:
        server.starttls()

        if settings.smtp_user and settings.smtp_password:
            server.login(settings.smtp_user, settings.smtp_password)

        server.send_message(msg)

async def send_password_reset_email(to_email: str, reset_url: str) -> None:
    subject = 'Reset your Transit password.'
    body = (
        f'Someone requested a password reset for your Transit account.\n\n'
        f'Reset link (expires in {settings.password_reset_expire_minutes} minutes):\n'
        f'{reset_url}\n\n'
        f'If you did not request this, you can safely ignore this email.'
    )

    if not settings.smtp_host:
        if settings.debug:
            print(f'[DEV EMAIL] To: {to_email} | Password reset link: {reset_url}')

        else:
            print('Warning: SMTP_HOST is not configured; password reset email skipped.')

        return

    await asyncio.to_thread(_send_smtp_email, to_email, subject, body)

    # Python's smtplib is synchronous (blocking).
    # 'asyncio.to_thread()' pushes '_send_smtp_email' onto a separate worker thread and awaits it without blocking any other requests.
