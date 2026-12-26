"""챗봇에게 함께 보여줄 회원·화면·추천 정보."""
from __future__ import annotations

from typing import Any

from ..recommendation.service import DEFAULT_AVAILABLE_MINUTES, make_recommendations
from ..room.progression import clamp_calories
from .keywords import RECOMMENDATION_KEYWORDS, mentions
from .prescriptions import region_text

ALLOWED_SPORTS = {"running", "cycling", "crossfit", "fitness"}
DEFAULT_MAX_TRAVEL = 20
MAX_RECOMMENDATIONS = 3
MAX_REASONS = 4
MAX_WORKOUT_ENTRIES = 5
# 화면이 보낸 글자 값과 받아들일 최대 길이
TEXT_LIMITS = {"province": 30, "district": 30, "transport": 20, "mood": 20, "mood_note": 80}


def clean_client_context(raw: Any) -> dict[str, Any]:
    """브라우저가 보낸 프로필에서 아는 값만, 정해진 길이와 범위로 받는다."""
    if not isinstance(raw, dict):
        return {}
    text = {name: str(raw.get(name, ""))[:limit] for name, limit in TEXT_LIMITS.items()}
    sports = raw.get("preferred_sports")
    sports = [str(item) for item in sports if str(item) in ALLOWED_SPORTS][:4] if isinstance(sports, list) else []
    try:
        max_travel = max(5, min(60, int(raw.get("max_travel_minutes", DEFAULT_MAX_TRAVEL))))
    except (TypeError, ValueError):
        max_travel = DEFAULT_MAX_TRAVEL
    return {
        "province": text["province"],
        "district": text["district"],
        "preferred_sports": sports,
        "transport": text["transport"],
        "max_travel_minutes": max_travel,
        "mood": text["mood"],
        "mood_note": text["mood_note"],
    }


def member_context(member: Any) -> dict[str, Any]:
    try:
        progress = member.workout_progress
    except Exception:
        progress = None
    entries = progress.entries if progress is not None and isinstance(progress.entries, list) else []
    return {
        "mode": "member",
        "nickname": member.nickname,
        "address": member.address,
        "total_calories": clamp_calories(progress.total_calories) if progress is not None else 0,
        "level": progress.level if progress is not None else 1,
        "recent_workout_entries": entries[:MAX_WORKOUT_ENTRIES],
    }


def _compact(row: dict[str, Any]) -> dict[str, Any]:
    return {
        "name": row.get("name", ""),
        "sport": row.get("sport", ""),
        "facility_type": row.get("facility_type", ""),
        "travel_time": row.get("travel_time", "확인 필요"),
        "distance_km": row.get("distance_km"),
        "score": row.get("score"),
        "reasons": list(row.get("reasons") or [])[:MAX_REASONS],
        "operation_notice": row.get("operation_notice", ""),
    }


def recommendation_context(message: str, member: Any, client_context: dict[str, Any]) -> dict[str, Any] | None:
    """장소나 날씨를 묻는 질문이면 추천 결과 위쪽 3개를 붙인다. 회원 주소가 없으면 화면의 지역을 쓴다."""
    if not mentions(message, RECOMMENDATION_KEYWORDS):
        return None
    region = str(member.address or "").strip() or region_text(client_context)
    if not region:
        return None
    payload = make_recommendations(
        region=region,
        sports=set(client_context.get("preferred_sports") or []),
        available=DEFAULT_AVAILABLE_MINUTES,
        max_travel=int(client_context.get("max_travel_minutes") or DEFAULT_MAX_TRAVEL),
    )
    return {
        "region": payload.get("region", ""),
        "environment_metrics": payload.get("environment", {}).get("metrics", {}),
        "recommendations": [_compact(row) for row in payload.get("recommendations", [])[:MAX_RECOMMENDATIONS]],
        "distance_source": payload.get("distance_source", ""),
        "fallback_used": bool(payload.get("fallback_used")),
        "operation_check": payload.get("operation_check", ""),
    }
