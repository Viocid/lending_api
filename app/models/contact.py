from datetime import datetime

from sqlalchemy import Boolean, DateTime, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.core.db import Base


class Contact(Base):
    __tablename__ = "contacts"

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    name: Mapped[str] = mapped_column(String(80))
    phone: Mapped[str] = mapped_column(String(20))
    email: Mapped[str] = mapped_column(String(320), index=True)
    comment: Mapped[str] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True)
    request_type: Mapped[str] = mapped_column(String(50))
    sentiment: Mapped[str] = mapped_column(String(50))
    suggested_reply: Mapped[str] = mapped_column(Text)
    ai_provider: Mapped[str] = mapped_column(String(50))
    ai_fallback_used: Mapped[bool] = mapped_column(Boolean)
    owner_email_sent: Mapped[bool] = mapped_column(Boolean)
    user_email_sent: Mapped[bool] = mapped_column(Boolean)
    client_ip: Mapped[str] = mapped_column(String(45))
