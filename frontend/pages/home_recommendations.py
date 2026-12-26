"""운동방 화면과 함께 내려보내는 추천. 로그인 전환 화면에서 미리 계산해 둔 결과가 있으면 그것을 쓴다."""
from __future__ import annotations

from django.http import HttpRequest

from ..common.coordinates import origin_or_none
from ..recommendation.service import DEFAULT_AVAILABLE_MINUTES, DEFAULT_MAX_TRAVEL_MINUTES, make_recommendations

PRELOADED_SESSION_KEY = "preloaded_home_recommendations"


def preload(request: HttpRequest) -> None:
    payload = make_recommendations(request.usim_member.address, set())
    request.session[PRELOADED_SESSION_KEY] = payload.get("recommendations", [])


def my_room_recommendations(request: HttpRequest) -> dict:
    """내 방 주소의 조건(좌표, 가능 시간, 이동 시간)으로 추천한다."""
    def load(origin):
        available = max(1, int(request.GET.get("available_minutes", DEFAULT_AVAILABLE_MINUTES)))
        max_travel = max(0, int(request.GET.get("max_travel_minutes", DEFAULT_MAX_TRAVEL_MINUTES)))
        preloaded = request.session.pop(PRELOADED_SESSION_KEY, None) if origin is None else None
        if preloaded is not None:
            return preloaded
        address = request.usim_member.address
        return make_recommendations(address, set(), available, max_travel, origin).get("recommendations", [])
    return _context(request, load)


def friend_room_recommendations(request: HttpRequest, address: str) -> dict:
    return _context(request, lambda origin: make_recommendations(address, set(), origin=origin).get("recommendations", []))


def _context(request: HttpRequest, load) -> dict:
    """추천은 부가 정보라서 실패해도 방은 열려야 한다."""
    try:
        origin = origin_or_none(request.GET)
        return {"initial_recommendations": load(origin), "location_loaded": origin is not None}
    except Exception:
        return {"initial_recommendations": [], "location_loaded": False}
