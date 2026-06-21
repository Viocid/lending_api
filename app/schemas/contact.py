from datetime import datetime
from typing import Annotated

from pydantic import BaseModel, ConfigDict, EmailStr, Field
from pydantic_extra_types.phone_numbers import PhoneNumber, PhoneNumberValidator

RussianPhoneNumber = Annotated[
    PhoneNumber,
    PhoneNumberValidator(default_region="RU", number_format="E164"),
]


class ContactCreate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    name: str = Field(min_length=2, max_length=80)
    phone: RussianPhoneNumber
    email: EmailStr
    comment: str = Field(min_length=1, max_length=2000)


class AIAnalysis(BaseModel):
    sentiment: str
    request_type: str
    suggested_reply: str
    provider: str
    fallback_used: bool = False


class EmailStatus(BaseModel):
    owner_sent: bool
    user_sent: bool
    detail: str


class ContactResponse(BaseModel):
    id: str
    created_at: datetime
    message: str
    ai: AIAnalysis
    email: EmailStatus


class MetricsResponse(BaseModel):
    total_requests: int = 0
    successful_contacts: int = 0
    failed_contacts: int = 0
    rate_limited: int = 0
    ai_fallbacks: int = 0
    last_contact_at: datetime | None = None
