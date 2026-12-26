"""추천 후보 만들기: DB 시설, 없으면 카카오 장소 검색 결과. 두 후보 모두 같은 모양의 행이 된다."""
from __future__ import annotations

from dataclasses import dataclass

from ..common.coordinates import Origin, distance_km
from .environment import Conditions
from .safety import unknown_safety
from .scoring import Score, score_facility, score_fallback, travel_minutes
from .sports import is_outdoor, sport_of

MAX_DISTANCE_KM = 500
MIN_EXERCISE_MINUTES = 10


@dataclass(frozen=True)
class Search:
    """한 번의 추천 요청에서 모든 후보가 함께 보는 값."""
    district: str
    sports: set[str]
    available: int
    max_travel: int
    origin: Origin | None
    from_gps: bool
    environment: dict
    conditions: Conditions

    def environment_reasons(self) -> list[str]:
        reasons = []
        if self.environment.get("weather"):
            reasons.append("기온·습도·강수·풍속 반영")
        if self.environment.get("air"):
            reasons.append("PM10·PM2.5 반영")
        return reasons

    def too_far(self, distance: float | None) -> bool:
        minutes = travel_minutes(distance)
        return minutes is not None and minutes > self.max_travel


def _distance_reasons(distance: float | None) -> list[str]:
    return [] if distance is None else [f"거리 {distance:.3f}km 반영"]


def _row(facility: dict, search: Search, sport: str, distance: float | None, score: Score, reasons: list[str], **more) -> dict:
    minutes = travel_minutes(distance)
    return {
        "id": 0,
        "name": facility["facility_name"],
        "sport": sport,
        "facility_type": facility["facility_type"],
        "address": facility["address"],
        "province": facility["city"],
        "district": facility["district"],
        "indoor": not is_outdoor(facility),
        "travel_time": minutes if minutes is not None else "확인 필요",
        "distance_km": round(distance, 3) if distance is not None else None,
        "latitude": facility.get("latitude"),
        "longitude": facility.get("longitude"),
        "available_exercise_minutes": max(MIN_EXERCISE_MINUTES, search.available),
        "score": score.final,
        "score_breakdown": score.breakdown(),
        "reasons": reasons,
        "source": facility["source"],
        **more,
        "safety": unknown_safety(),
    }


def _facility_distance(facility: dict, origin: Origin | None) -> float | None:
    """원본 좌표로 잰 직선거리를 우선하고, 잴 수 없을 때만 DB가 계산한 거리를 쓴다.

    잘못된 좌표나 단위 때문에 10,000km 같은 값이 보이는 것을 막는다.
    """
    distance = distance_km(origin, facility.get("latitude"), facility.get("longitude")) if origin else None
    if distance is not None or facility.get("db_distance_km") is None:
        return distance
    try:
        return float(facility["db_distance_km"])
    except (TypeError, ValueError):
        return None


def _from_facility(facility: dict, search: Search) -> dict | None:
    sport = sport_of(facility)
    if search.sports and sport not in search.sports:
        return None
    distance = _facility_distance(facility, search.origin)
    if distance is not None and (distance < 0 or distance > MAX_DISTANCE_KM):
        return None
    if search.too_far(distance):
        return None
    score = score_facility(distance, search.max_travel, search.conditions, is_outdoor(facility))
    notice = facility.get("operation_notice", "")
    reasons = [
        "현재 위치 주변 시설" if search.from_gps else f"{search.district} 시설 DB 일치",
        "시설 기본정보 확인",
        *_distance_reasons(distance),
        *score.reasons,
        *search.environment_reasons(),
        *(["시설 운영·휴무 공지 확인"] if notice else []),
    ]
    return _row(
        facility, search, sport, distance, score, reasons,
        homepage=facility.get("homepage", ""), operation_notice=notice,
    )


def _from_fallback(facility: dict, search: Search) -> dict | None:
    distance = facility.get("db_distance_km")
    if search.too_far(distance):
        return None
    reasons = [
        "DB에 일치 시설이 없어 카카오 장소 검색으로 보완",
        "외부 장소 검색 결과는 운영정보 확인 필요",
        *_distance_reasons(distance),
        *search.environment_reasons(),
    ]
    return _row(
        facility, search, facility.get("fallback_sport") or sport_of(facility), distance,
        score_fallback(distance, search.max_travel), reasons,
        homepage=facility.get("homepage", ""), operation_notice="",
    )


def _numbered(rows) -> list[dict]:
    """조건에 맞는 후보에만 1번부터 번호를 매긴다."""
    return [{**row, "id": number} for number, row in enumerate((row for row in rows if row), start=1)]


def facility_rows(facilities: list[dict], search: Search) -> list[dict]:
    return _numbered(_from_facility(facility, search) for facility in facilities)


def fallback_rows(places: list[dict], search: Search) -> list[dict]:
    return _numbered(_from_fallback(place, search) for place in places)
