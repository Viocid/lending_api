import json
import logging

import httpx

from app.core.config import settings
from app.schemas.contact import AIAnalysis, ContactCreate

logger = logging.getLogger(__name__)


class AIService:
    async def analyze(self, contact: ContactCreate) -> AIAnalysis:
        if not settings.openai_api_key:
            return self._fallback(contact)

        try:
            async with httpx.AsyncClient(timeout=settings.openai_timeout) as client:
                response = await client.post(
                    "https://api.openai.com/v1/responses",
                    headers={"Authorization": f"Bearer {settings.openai_api_key}"},
                    json={
                        "model": settings.openai_model,
                        "input": (
                            "Проанализируй обращение. Верни только JSON с полями "
                            "sentiment, request_type, suggested_reply.\n"
                            f"{contact.model_dump_json()}"
                        ),
                    },
                )
                response.raise_for_status()
                data = response.json()

            text = data.get("output_text") or data["output"][0]["content"][0]["text"]
            result = json.loads(text)
            return AIAnalysis(**result, provider="openai")
        except Exception as exc:
            logger.warning("AI provider unavailable, fallback used: %s", exc)
            return self._fallback(contact)

    @staticmethod
    def _fallback(contact: ContactCreate) -> AIAnalysis:
        comment = contact.comment.lower()
        request_type = "project" if any(
            word in comment for word in ("проект", "разработка", "сайт", "api")
        ) else "general"
        sentiment = "urgent" if any(
            word in comment for word in ("срочно", "важно", "проблема")
        ) else "neutral"
        return AIAnalysis(
            sentiment=sentiment,
            request_type=request_type,
            suggested_reply=(
                f"{contact.name}, спасибо за обращение. "
                "Я получил сообщение и скоро вернусь с ответом."
            ),
            provider="fallback",
            fallback_used=True,
        )


ai_service = AIService()
