from datetime import datetime, timezone
from uuid import uuid4

from sqlalchemy.ext.asyncio import AsyncSession

from app.models.contact import Contact
from app.repositories.contact import ContactRepository
from app.schemas.contact import ContactCreate, ContactResponse
from app.services.ai import ai_service
from app.services.email import email_service
from app.services.metrics import increment_metric


class ContactService:
    async def process(
        self,
        contact: ContactCreate,
        client_ip: str,
        session: AsyncSession,
    ) -> ContactResponse:
        created_at = datetime.now(timezone.utc)
        analysis = await ai_service.analyze(contact)
        email_status = await email_service.send_notifications(contact, analysis)
        contact_id = str(uuid4())
        repository = ContactRepository(session)
        await repository.create(Contact(
            id=contact_id,
            name=contact.name,
            phone=str(contact.phone),
            email=str(contact.email),
            comment=contact.comment,
            created_at=created_at,
            request_type=analysis.request_type,
            sentiment=analysis.sentiment,
            suggested_reply=analysis.suggested_reply,
            ai_provider=analysis.provider,
            ai_fallback_used=analysis.fallback_used,
            owner_email_sent=email_status.owner_sent,
            user_email_sent=email_status.user_sent,
            client_ip=client_ip,
        ))
        increment_metric("successful_contacts", last_contact_at=created_at)
        if analysis.fallback_used:
            increment_metric("ai_fallbacks")

        return ContactResponse(
            id=contact_id,
            created_at=created_at,
            message="Contact request accepted",
            ai=analysis,
            email=email_status,
        )


contact_service = ContactService()
