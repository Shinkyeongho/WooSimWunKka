"""질문 하나에 답하는 순서: 근거 모으기 → 질문 묶음 만들기 → OpenAI에 묻기."""
from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from django.conf import settings
from django.utils import timezone

from .client import ask, openai_key
from .context import clean_client_context, member_context, recommendation_context
from .prescriptions import prescription_context
from .prompt import SYSTEM_INSTRUCTIONS, build_prompt

CHATBOT_ONLY = {"status": "로컬 챗봇 단독 테스트 모드 - 추천 DB/실시간 공공데이터 미연결"}
RECOMMENDATION_FAILED = {"status": "추천 데이터 조회 실패 - 실시간 상태를 추측하지 말 것"}
PRESCRIPTION_FAILED = {
    "status": "prescription_query_failed",
    "message": "운동처방 데이터 조회 실패 - 데이터 기반 추천을 하지 말 것",
    "records": [],
}


@dataclass
class ChatResult:
    reply: str
    recommendations: list[dict[str, Any]]
    recommendation_context_used: bool


def _or_failure(load: Callable[[], dict | None], failure: dict) -> dict | None:
    """근거 데이터는 부가 정보라서 조회에 실패해도 챗봇은 답해야 한다. 대신 실패했다고 알려준다."""
    try:
        return load()
    except Exception:
        return failure


def generate_chat_reply(
    *,
    message: str,
    history: list[dict[str, str]],
    member: Any,
    client_context: Any = None,
) -> ChatResult:
    api_key = openai_key()
    client = clean_client_context(client_context)
    if getattr(settings, "CHATBOT_ONLY_MODE", False):
        # 화면 → Django → OpenAI 연결만 확인하는 모드. 추천 DB와 공공데이터는 건드리지 않는다.
        recommendation, prescription = CHATBOT_ONLY, None
    else:
        recommendation = _or_failure(lambda: recommendation_context(message, member, client), RECOMMENDATION_FAILED)
        prescription = _or_failure(lambda: prescription_context(message, client), PRESCRIPTION_FAILED)

    context = {
        "request_time": timezone.now().isoformat(),
        "member": member_context(member),
        "client_profile": client,
        "recommendation_context": recommendation,
        "exercise_prescription_context": prescription,
    }
    reply = ask(api_key, SYSTEM_INSTRUCTIONS, build_prompt(context, history, message))
    return ChatResult(
        reply=reply,
        recommendations=(recommendation or {}).get("recommendations", []),
        recommendation_context_used=recommendation is not None,
    )
