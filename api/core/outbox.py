"""Giden e-posta ve SMS. Yeni bir sağlayıcı eklemek, aynı `send` yöntemine sahip tek bir sınıf yazmaktır.

Katman: çekirdek. Servisler yalnız Mailer ve SmsSender arayüzünü bilir; gerçek göndericiyi create_app seçer
(build_mailer, build_sms). Local ortamda mailler ve SMS'ler gerçekten gönderilmez, log'a yazılır.
"""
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
    """E-posta gönderici arayüzü: send yöntemi olan her sınıf bunun yerine geçebilir (Protocol)."""

    def send(self, to: str, subject: str, body: str) -> None:
        """Verilen adrese konu ve gövdeyle e-posta gönderir."""
        ...


class SmsSender(Protocol):
    """SMS gönderici arayüzü."""

    def send(self, phone: str, body: str) -> None:
        """Verilen numaraya SMS gönderir."""
        ...


class LogMailer:
    """Yalnız yerel geliştirme için: maili göndermez, log'a yazar. Doğrulama kodu log'da görünür."""

    def send(self, to: str, subject: str, body: str) -> None:
        """Maili göndermek yerine log satırı olarak yazar."""
        logger.info("MAIL to=%s subject=%s body=%s", to, subject, body)


class SmtpMailer:
    """Gerçek SMTP sunucusu üzerinden mail gönderir (canlı ortam)."""

    def __init__(self, settings: Settings) -> None:
        """SMTP ayarlarını alır."""
        self._settings = settings

    def send(self, to: str, subject: str, body: str) -> None:
        """SMTP sunucusuna TLS ile bağlanıp maili gönderir. Gönderilemezse 503 hatası verir."""
        s = self._settings
        message = EmailMessage()
        message["From"], message["To"], message["Subject"] = s.smtp_from, to, subject
        message.set_content(body)
        # Sunucuya ulaşılamazsa kullanıcıya "doğrulama şu an kullanılamıyor" (503) denir, ham hata sızdırılmaz.
        try:
            with smtplib.SMTP(s.smtp_host, s.smtp_port, timeout=SMTP_TIMEOUT_SECONDS) as client:
                # Parola ve kod şifrelenmemiş bağlantıda gitmesin diye TLS zorunludur.
                client.starttls(context=ssl.create_default_context())
                if s.smtp_user:
                    client.login(s.smtp_user, s.smtp_password)
                client.send_message(message)
        except (OSError, smtplib.SMTPException) as exc:
            logger.exception("mail could not be sent")
            raise AppError("verify.unavailable", 503) from exc


class LogSms:
    """Yalnız yerel geliştirme için: SMS göndermez, log'a yazar."""

    def send(self, phone: str, body: str) -> None:
        """SMS göndermek yerine log satırı olarak yazar."""
        logger.info("SMS to=%s body=%s", phone, body)


class UnavailableSms:
    """SMS sağlayıcısı bağlanana kadar canlı ortamda kullanılır: her gönderimi 503 ile reddeder."""

    def send(self, phone: str, body: str) -> None:
        """Her zaman 503 verir: SMS sağlayıcısı henüz bağlı değil."""
        raise AppError("verify.unavailable", 503)


def build_mailer(settings: Settings) -> Mailer:
    """SMTP ayarı varsa gerçek göndericiyi, yoksa log'a yazan göndericiyi seçer."""
    return SmtpMailer(settings) if settings.smtp_host else LogMailer()


def build_sms(settings: Settings) -> SmsSender:
    """Local ortamda log'a yazan, diğer ortamlarda reddeden SMS göndericiyi seçer."""
    return LogSms() if settings.is_local else UnavailableSms()
