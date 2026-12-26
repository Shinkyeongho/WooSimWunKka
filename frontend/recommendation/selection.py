"""회원이 고른 추천 시설을 그때의 점수·이유와 함께 저장한다."""
from __future__ import annotations

from ..models import Member, SelectedRecommendation


def _text(payload: dict, name: str) -> str:
    return str(payload.get(name) or "")


def _coordinate(value: object) -> float | None:
    try:
        number = None if value in (None, "") else float(value)
    except (TypeError, ValueError):
        return None
    return number if number == number else None  # NaN은 저장하지 않는다


def _score(payload: dict) -> int:
    try:
        return max(0, min(99, int(payload.get("score", 0))))
    except (TypeError, ValueError):
        return 0


def save_selection(member: Member, name: str, payload: dict) -> SelectedRecommendation:
    snapshot = {
        "facility_type": _text(payload, "facility_type"),
        "province": _text(payload, "province"),
        "district": _text(payload, "district"),
        "indoor": bool(payload.get("indoor")),
        "distance_km": payload.get("distance_km"),
        "travel_time": payload.get("travel_time"),
        "score_breakdown": payload.get("score_breakdown") or {},
        "reasons": payload.get("reasons") or [],
        "operation_notice": _text(payload, "operation_notice"),
        "safety": payload.get("safety") or {},
        "source": _text(payload, "source"),
    }
    return SelectedRecommendation.objects.create(
        member=member,
        facility_name=name[:200],
        sport=_text(payload, "sport")[:40],
        address=_text(payload, "address")[:300],
        latitude=_coordinate(payload.get("latitude")),
        longitude=_coordinate(payload.get("longitude")),
        score=_score(payload),
        recommendation_snapshot=snapshot,
    )
