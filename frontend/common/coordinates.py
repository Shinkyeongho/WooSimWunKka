"""좌표 확인과 거리 계산. 좌표는 언제나 (위도, 경도) 순서로 다룬다."""
from __future__ import annotations

import math
from collections.abc import Mapping

Origin = tuple[float, float]


def is_latitude(value: float) -> bool:
    return -90 <= value <= 90


def is_longitude(value: float) -> bool:
    return -180 <= value <= 180


def _number(text: str | None) -> float | None:
    return float(text) if text else None


def origin_or_none(query: Mapping[str, str]) -> Origin | None:
    """화면 주소의 좌표를 읽는다. 쓸 수 없는 좌표면 None (숫자가 아니면 ValueError)."""
    latitude, longitude = _number(query.get("latitude")), _number(query.get("longitude"))
    if latitude is None or longitude is None:
        return None
    if not is_latitude(latitude) or not is_longitude(longitude) or latitude == longitude == 0:
        return None
    return latitude, longitude


def origin_or_error(query: Mapping[str, str]) -> Origin | None:
    """추천 API의 좌표를 읽는다. 잘못된 좌표는 이유를 담은 ValueError로 알린다."""
    latitude = _number((query.get("latitude") or "").strip())
    longitude = _number((query.get("longitude") or "").strip())
    if latitude is not None and not is_latitude(latitude):
        raise ValueError("위도 범위가 올바르지 않습니다.")
    if longitude is not None and not is_longitude(longitude):
        raise ValueError("경도 범위가 올바르지 않습니다.")
    if (latitude is None) != (longitude is None):
        raise ValueError("위도와 경도를 함께 보내야 합니다.")
    if latitude is None or latitude == longitude == 0:
        return None
    return latitude, longitude


def distance_km(origin: tuple, latitude: object, longitude: object) -> float | None:
    """두 지점의 직선거리(km). 좌표가 숫자가 아니면 None."""
    try:
        lat, lng = float(latitude), float(longitude)
        p1, p2 = math.radians(origin[0]), math.radians(lat)
        dp, dl = math.radians(lat - origin[0]), math.radians(lng - origin[1])
        value = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
        return 6371 * 2 * math.atan2(math.sqrt(value), math.sqrt(1 - value))
    except (TypeError, ValueError):
        return None
