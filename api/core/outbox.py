"""Outgoing e-mail and SMS. A new provider is one class with the same `send` method."""
from __future__ import annotations

import logging
import smtplib
import ssl
from email.message import EmailMessage
from typing import Protocol

from api.config.settings import Settings
from api.core.errors import AppError

logger = logging.getLogger("destekol.outbox")
SMTP_TIMEOUT_SECONDS = 15


class Mailer(Protocol):
    def send(self, to: str, subject: str, body: str) -> None: ...


class SmsSender(Protocol):
    def send(self, phone: str, body: str) -> None: ...


class LogMailer:
    """Local development only: the log contains the code."""

    def send(self, to: str, subject: str, body: str) -> None:
        logger.info("MAIL to=%s subject=%s body=%s", to, subject, body)


class SmtpMailer:
    def __init__(self, settings: Settings) -> None:
        self._settings = settings

    def send(self, to: str, subject: str, body: str) -> None:
        s = self._settings
        message = EmailMessage()
        message["From"], message["To"], message["Subject"] = s.smtp_from, to, subject
        message.set_content(body)
        try:
            with smtplib.SMTP(s.smtp_host, s.smtp_port, timeout=SMTP_TIMEOUT_SECONDS) as client:
                client.starttls(context=ssl.create_default_context())
                if s.smtp_user:
                    client.login(s.smtp_user, s.smtp_password)
                client.send_message(message)
        except (OSError, smtplib.SMTPException) as exc:
            logger.exception("mail could not be sent")
            raise AppError("verify.unavailable", 503) from exc


class LogSms:
    """Local development only: the log contains the code."""

    def send(self, phone: str, body: str) -> None:
        logger.info("SMS to=%s body=%s", phone, body)


class UnavailableSms:
    """Used outside 'local' until a provider is connected."""

    def send(self, phone: str, body: str) -> None:
        raise AppError("verify.unavailable", 503)


def build_mailer(settings: Settings) -> Mailer:
    return SmtpMailer(settings) if settings.smtp_host else LogMailer()


def build_sms(settings: Settings) -> SmsSender:
    return LogSms() if settings.is_local else UnavailableSms()
