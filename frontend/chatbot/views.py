"""AI 코치 대화 API. 최근 대화는 세션에만 둔다."""
from __future__ import annotations

import json
import logging

from django.http import JsonResponse
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_POST

from ..accounts.access import app_access_required
from ..common.responses import json_error, read_json
from .prompt import MAX_HISTORY_ITEMS
from .service import generate_chat_reply

logger = logging.getLogger(__name__)

CHAT_HISTORY_SESSION_KEY = "usim_chat_history_v1"
MAX_MESSAGE_LENGTH = 600
MAX_SAVED_REPLY_LENGTH = 1800


def _history(request) -> list[dict]:
    history = request.session.get(CHAT_HISTORY_SESSION_KEY, [])
    if not isinstance(history, list):
        return []
    return [row for row in history if isinstance(row, dict)][-MAX_HISTORY_ITEMS:]


def _remember(request, history: list[dict], message: str, reply: str) -> None:
    history = [
        *history,
        {"role": "user", "content": message},
        {"role": "assistant", "content": reply[:MAX_SAVED_REPLY_LENGTH]},
    ]
    request.session[CHAT_HISTORY_SESSION_KEY] = history[-MAX_HISTORY_ITEMS:]


@never_cache
@app_access_required
@require_POST
def chatbot_message(request):
    try:
        body = read_json(request)
    except json.JSONDecodeError:
        body = None
    if not isinstance(body, dict):
        return json_error("요청 형식이 올바르지 않습니다.", 400)
    message = str(body.get("message", "")).strip()
    if not message:
        return json_error("메시지를 입력해 주세요.", 400)
    if len(message) > MAX_MESSAGE_LENGTH:
        return json_error(f"메시지는 {MAX_MESSAGE_LENGTH}자 이하로 입력해 주세요.", 400)

    history = _history(request)
    try:
        result = generate_chat_reply(
            message=message, history=history, member=request.usim_member, client_context=body.get("profile")
        )
    except RuntimeError as exc:
        logger.warning("Chatbot configuration/runtime error: %s", exc)
        return json_error(str(exc), 503)
    except Exception:
        logger.exception("Chatbot request failed")
        return json_error("AI 코치가 잠시 쉬고 있어요. 잠시 후 다시 시도해 주세요.", 502)

    _remember(request, history, message, result.reply)
    return JsonResponse({
        "reply": result.reply,
        "recommendations": result.recommendations,
        "recommendation_context_used": result.recommendation_context_used,
    })


@never_cache
@app_access_required
@require_POST
def chatbot_clear(request):
    request.session.pop(CHAT_HISTORY_SESSION_KEY, None)
    request.session.modified = True
    return JsonResponse({"ok": True})
