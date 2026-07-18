from __future__ import annotations

import smtplib
from unittest.mock import MagicMock

import pytest

from myapp.services.email_service import (
    EmailMessage,
    EmailServiceError,
    InMemoryEmailService,
    SmtpEmailService,
)

pytestmark = pytest.mark.unit


def test_send_welcome_email_records_it():
    service = InMemoryEmailService()
    email = service.send_welcome_email("alice@example.com", "alice")
    assert email.to == "alice@example.com"
    assert "Welcome" in email.subject
    assert service.sent == [email]


def test_send_password_changed_email_records_it():
    service = InMemoryEmailService()
    email = service.send_password_changed_email("alice@example.com")
    assert "password" in email.subject.lower()
    assert service.sent == [email]


def test_multiple_sends_accumulate():
    service = InMemoryEmailService()
    service.send_welcome_email("a@example.com", "a")
    service.send_password_changed_email("a@example.com")
    assert len(service.sent) == 2


@pytest.fixture
def mock_smtp_server():
    smtp = MagicMock()
    smtp.starttls = MagicMock()
    smtp.login = MagicMock()
    smtp.send_message = MagicMock()
    smtp.__enter__ = MagicMock(return_value=smtp)
    smtp.__exit__ = MagicMock(return_value=False)
    return smtp


@pytest.fixture
def smtp_service() -> SmtpEmailService:
    return SmtpEmailService(
        smtp_host="smtp.example.com",
        smtp_port=587,
        smtp_user="user",
        smtp_password="pass",
        default_from_email="noreply@myapp.com",
    )


class TestSmtpEmailService:
    def test_send_email_uses_tls_and_login(self, mocker, smtp_service, mock_smtp_server):
        mocker.patch("smtplib.SMTP", return_value=mock_smtp_server)

        result = smtp_service.send_email(
            EmailMessage(to=["alice@example.com"], subject="Hi", body="Hello there")
        )

        assert result is True
        mock_smtp_server.starttls.assert_called_once()
        mock_smtp_server.login.assert_called_once_with("user", "pass")
        mock_smtp_server.send_message.assert_called_once()

    def test_send_email_skips_tls_when_disabled(self, mocker, mock_smtp_server):
        mocker.patch("smtplib.SMTP", return_value=mock_smtp_server)
        service = SmtpEmailService(
            smtp_host="smtp.example.com",
            smtp_port=25,
            smtp_user="user",
            smtp_password="pass",
            default_from_email="noreply@myapp.com",
            use_tls=False,
        )

        service.send_email(EmailMessage(to=["alice@example.com"], subject="Hi", body="Hello"))

        mock_smtp_server.starttls.assert_not_called()

    def test_send_email_attaches_html_body_when_given(self, mocker, smtp_service, mock_smtp_server):
        mocker.patch("smtplib.SMTP", return_value=mock_smtp_server)

        smtp_service.send_email(
            EmailMessage(
                to=["alice@example.com"], subject="Hi", body="plain", html_body="<p>html</p>"
            )
        )

        sent_msg = mock_smtp_server.send_message.call_args[0][0]
        assert sent_msg.is_multipart()
        parts = [p.get_content_type() for p in sent_msg.get_payload()]
        assert "text/html" in parts

    def test_send_email_wraps_smtp_exception(self, mocker, smtp_service, mock_smtp_server):
        mocker.patch("smtplib.SMTP", return_value=mock_smtp_server)
        mock_smtp_server.send_message.side_effect = smtplib.SMTPException("boom")

        with pytest.raises(EmailServiceError, match="Failed to send"):
            smtp_service.send_email(EmailMessage(to=["a@example.com"], subject="Hi", body="Hi"))

    def test_send_welcome_email_builds_expected_subject(
        self, mocker, smtp_service, mock_smtp_server
    ):
        mocker.patch("smtplib.SMTP", return_value=mock_smtp_server)

        result = smtp_service.send_welcome_email("alice@example.com", "alice")

        assert result is True
        sent_msg = mock_smtp_server.send_message.call_args[0][0]
        assert sent_msg["Subject"] == "Welcome to MyApp!"

    def test_send_password_reset_email_includes_token_in_link(
        self, mocker, smtp_service, mock_smtp_server
    ):
        mocker.patch("smtplib.SMTP", return_value=mock_smtp_server)

        smtp_service.send_password_reset_email("alice@example.com", "reset-token-123")

        sent_msg = mock_smtp_server.send_message.call_args[0][0]
        assert sent_msg["Subject"] == "Password Reset Request"
        body_part = sent_msg.get_payload()[0].get_payload()
        assert "reset-token-123" in body_part
