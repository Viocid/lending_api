from sqlalchemy.ext.asyncio import AsyncSession

from app.models.contact import Contact


class ContactRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def create(self, contact: Contact) -> None:
        self.session.add(contact)
        try:
            await self.session.commit()
        except Exception:
            await self.session.rollback()
            raise
