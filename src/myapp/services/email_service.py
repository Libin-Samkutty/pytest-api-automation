from __future__ import annotations

import logging
import smtplib
from dataclasses import dataclass
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText

logger = logging.getLogger(__name__)


@dataclass
class SentEmail:
    to: str
    subject: str
    body: str


class InMemoryEmailService:
    """In-memory notification stub - no network code. Tests exercise this
    directly (see conftest fixtures), not real SMTP."""

    def __init__(self) -> None:
        self.sent: list[SentEmail] = []

    def send_welcome_email(self, to: str, username: str) -> SentEmail:
        return self._send(to, "Welcome to HealthSaaS", f"Hi {username}, welcome aboard!")

    def send_password_changed_email(self, to: str) -> SentEmail:
        return self._send(to, "Your password was changed", "If this wasn't you, contact support.")

    def _send(self, to: str, subject: str, body: str) -> SentEmail:
        email = SentEmail(to=to, subject=subject, body=body)
        self.sent.append(email)
        return email


@dataclass
class EmailMessage:
    to: list[str]
    subject: str
    body: str
    html_body: str | None = None
    from_email: str | None = None


class EmailServiceError(Exception):
    pass


class SmtpEmailService:
    """Real SMTP delivery via `smtplib` - MIME multipart with optional HTML
    alternative, TLS, and auth. Tested by mocking `smtplib.SMTP` end-to-end
    (see `tests/unit/services/test_email_service.py`)."""

    def __init__(
        self,
        smtp_host: str,
        smtp_port: int,
        smtp_user: str,
        smtp_password: str,
        default_from_email: str,
        use_tls: bool = True,
    ) -> None:
        self.smtp_host = smtp_host
        self.smtp_port = smtp_port
        self.smtp_user = smtp_user
        self.smtp_password = smtp_password
        self.default_from_email = default_from_email
        self.use_tls = use_tls

    def send_email(self, message: EmailMessage) -> bool:
        msg = MIMEMultipart("alternative")
        msg["Subject"] = message.subject
        msg["From"] = message.from_email or self.default_from_email
        msg["To"] = ", ".join(message.to)
        msg.attach(MIMEText(message.body, "plain"))
        if message.html_body:
            msg.attach(MIMEText(message.html_body, "html"))

        try:
            with smtplib.SMTP(self.smtp_host, self.smtp_port) as server:
                if self.use_tls:
                    server.starttls()
                server.login(self.smtp_user, self.smtp_password)
                server.send_message(msg)
        except smtplib.SMTPException as exc:
            logger.warning("Failed to send email %r: %s", message.subject, exc)
            raise EmailServiceError(f"Failed to send email: {exc!s}") from exc

        logger.info("Sent email %r to %s", message.subject, message.to)
        return True

    def send_welcome_email(self, user_email: str, username: str) -> bool:
        return self.send_email(
            EmailMessage(
                to=[user_email],
                subject="Welcome to MyApp!",
                body=f"Hello {username},\n\nWelcome to MyApp!",
                html_body=f"<h1>Hello {username}</h1><p>Welcome to MyApp!</p>",
            )
        )

    def send_password_reset_email(self, user_email: str, reset_token: str) -> bool:
        reset_link = f"https://myapp.com/reset-password?token={reset_token}"
        return self.send_email(
            EmailMessage(
                to=[user_email],
                subject="Password Reset Request",
                body=f"Reset your password: {reset_link}",
                html_body=f'<p>Reset your password: <a href="{reset_link}">{reset_link}</a></p>',
            )
        )
