import logging
import smtplib
from email.message import EmailMessage

from starlette.concurrency import run_in_threadpool

from app.core.config import settings
from app.schemas.contact import AIAnalysis, ContactCreate, EmailStatus

logger = logging.getLogger(__name__)


class EmailService:
    async def send_notifications(
        self,
        contact: ContactCreate,
        analysis: AIAnalysis,
    ) -> EmailStatus:
        if not settings.smtp_configured:
            logger.warning("SMTP is not configured, email notifications skipped")
            return EmailStatus(
                owner_sent=False,
                user_sent=False,
                detail="SMTP is not configured",
            )

        owner_message = self._build_owner_message(contact, analysis)
        user_message = self._build_user_message(contact, analysis)

        try:
            await run_in_threadpool(self._send_many, [owner_message, user_message])
        except Exception:
            logger.exception("Email notification failed")
            return EmailStatus(
                owner_sent=False,
                user_sent=False,
                detail="Email delivery failed",
            )

        return EmailStatus(
            owner_sent=True,
            user_sent=True,
            detail="Notifications sent",
        )

    def _build_owner_message(
        self,
        contact: ContactCreate,
        analysis: AIAnalysis,
    ) -> EmailMessage:
        message = EmailMessage()
        message["Subject"] = f"New landing contact: {analysis.request_type}"
        message["From"] = settings.from_email
        message["To"] = settings.owner_email
        message.set_content(
            "\n".join(
                (
                    f"Name: {contact.name}",
                    f"Email: {contact.email}",
                    f"Phone: {contact.phone}",
                    f"Type: {analysis.request_type}",
                    f"Sentiment: {analysis.sentiment}",
                    "",
                    contact.comment,
                )
            )
        )
        return message

    def _build_user_message(
        self,
        contact: ContactCreate,
        analysis: AIAnalysis,
    ) -> EmailMessage:
        message = EmailMessage()
        message["Subject"] = "Ваше обращение получено"
        message["From"] = settings.from_email
        message["To"] = contact.email
        message.set_content(analysis.suggested_reply)
        return message

    def _send_many(self, messages: list[EmailMessage]) -> None:
        with smtplib.SMTP(
            settings.smtp_host,
            settings.smtp_port,
            timeout=settings.smtp_timeout,
        ) as smtp:
            if settings.smtp_use_tls:
                smtp.starttls()
            smtp.login(settings.smtp_username, settings.smtp_password)
            for message in messages:
                smtp.send_message(message)


email_service = EmailService()
