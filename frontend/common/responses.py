"""JSON 요청 읽기와 오류 응답의 공통 모양."""
from __future__ import annotations

import json

from django.http import HttpRequest, JsonResponse


def json_error(message: str, status: int, **extra) -> JsonResponse:
    return JsonResponse({"error": message, **extra}, status=status)


def read_json(request: HttpRequest):
    """요청 본문을 읽는다. 비어 있으면 {}, JSON이 아니면 ValueError."""
    return json.loads(request.body or "{}")


def read_json_or_empty(request: HttpRequest):
    """JSON이 아니면 빈 요청으로 본다."""
    try:
        return read_json(request)
    except ValueError:
        return {}
