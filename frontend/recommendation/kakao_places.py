"""DB에 맞는 시설이 없을 때 쓰는 카카오 장소 검색. 결과는 DB에 저장하지 않고 이번 응답에만 쓴다."""
from __future__ import annotations

import requests

from ..common.coordinates import Origin, distance_km
from ..public_data.kakao import KEYWORD, kakao_documents, kakao_key
from .location import region_coordinate

KEYWORDS = {
    "fitness": ("헬스장", "피트니스", "체력단련장", "스포츠센터"),
    "running": ("공원", "운동장", "산책로", "육상경기장"),
    "cycling": ("자전거", "자전거대여소", "체육공원", "공원"),
    "crossfit": ("크로스핏", "기능성 트레이닝", "체육관"),
    "swimming": ("수영장", "체육센터"),
    "badminton": ("배드민턴장", "체육관", "체육센터"),
}
ANY_SPORT_KEYWORDS = ("체육시설",)
MAX_KEYWORDS = 4
# 지역 이름으로 찾으면 중심점에서 시설이 멀 수 있어 5km까지 본다.
RADIUS_M = 5000
# 장소 검색에는 주변 부대시설도 섞인다. 운동과 관계없는 이름은 뺀다.
NOT_FACILITIES = ("주차장", "주차", "식당", "카페", "모텔", "호텔", "화장실", "놀이터", "반려견")


def _keywords(sports: set[str]) -> tuple[str, ...]:
    words = tuple(word for sport in sports for word in KEYWORDS.get(sport, ()))
    return (words or ANY_SPORT_KEYWORDS)[:MAX_KEYWORDS]


def _search(keyword: str, origin: Origin, key: str) -> list[dict]:
    params = {"query": keyword, "x": origin[1], "y": origin[0], "radius": RADIUS_M, "size": 15, "sort": "distance"}
    try:
        return kakao_documents(KEYWORD, params, key=key, timeout=4)
    except (ValueError, requests.RequestException):
        return []


def _is_facility(place: dict) -> bool:
    text = f"{place.get('place_name') or ''} {place.get('category_name') or ''}"
    return not any(word in text for word in NOT_FACILITIES)


def _coordinates(place: dict) -> Origin | None:
    try:
        return float(place["y"]), float(place["x"])
    except (KeyError, TypeError, ValueError):
        return None


def _facility(place: dict, keyword: str, sport: str, point: Origin, origin: Origin) -> dict:
    address = place.get("address_name") or ""
    city, district, *_ = [*address.split(), "", ""]
    return {
        "facility_name": place.get("place_name") or "시설명 미등록",
        "facility_type": place.get("category_name") or keyword,
        "address": place.get("road_address_name") or address,
        "city": city,
        "district": district,
        "latitude": point[0],
        "longitude": point[1],
        "homepage": place.get("place_url") or "",
        "hours": "",
        "source": "Kakao Local fallback",
        "fallback_sport": sport,
        "db_distance_km": distance_km(origin, *point),
    }


def search_places(origin: Origin | None, region: str, sports: set[str]) -> list[dict]:
    key = kakao_key()
    if not key:
        return []
    origin = origin or region_coordinate(region)
    if origin is None:
        return []
    sport = next(iter(sports), "fitness")
    result, seen = [], set()
    for keyword in _keywords(sports):
        for place in _search(keyword, origin, key):
            place_id = place.get("id") or f"{place.get('place_name')}:{place.get('x')}:{place.get('y')}"
            point = _coordinates(place)
            if place_id in seen or point is None or not _is_facility(place):
                continue
            seen.add(place_id)
            result.append(_facility(place, keyword, sport, point, origin))
    return result
