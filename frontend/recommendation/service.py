"""지역·시설·환경 데이터를 DB 우선으로 모아 추천 결과를 만든다.

시설 찾기(facilities) → 환경 확인(environment) → 후보와 점수(candidates, scoring)
→ 안전 정보(safety) → 운영정보(operation) 순서로 진행하고, 여기에는 순서만 둔다.
"""
from __future__ import annotations

from pathlib import Path

from django.conf import settings

from ..common.coordinates import Origin
from ..common.env import load_env_file
from ..public_data.regions import split_region
from .candidates import Search, facility_rows, fallback_rows
from .environment import Conditions, environment_for_region
from .facilities import facilities_for_region
from .kakao_places import search_places
from .location import region_coordinate, region_for_coordinate
from .operation import attach_live_operation
from .safety import attach_safety
from .sports import canonical_sports

DEFAULT_AVAILABLE_MINUTES = 60
DEFAULT_MAX_TRAVEL_MINUTES = 20
FACILITY_LIMIT = 1000
RESULT_LIMIT = 20
LIVE_CHECK_LIMIT = 10


def _best_first(row: dict) -> tuple:
    """점수가 높은 순서, 같으면 가까운 순서. 거리를 모르면 뒤로 보낸다."""
    return -row["score"], row["distance_km"] if row["distance_km"] is not None else 999999


def make_recommendations(
    region: str,
    sports: set[str],
    available: int = DEFAULT_AVAILABLE_MINUTES,
    max_travel: int = DEFAULT_MAX_TRAVEL_MINUTES,
    origin: Origin | None = None,
) -> dict:
    """origin은 사용자가 보낸 GPS 좌표. 없으면 지역 이름의 중심 좌표를 쓴다."""
    load_env_file(Path(settings.BASE_DIR) / ".env")
    sido, district = split_region(region)
    if not sido:
        return {"region": region, "facilities": [], "recommendations": [], "environment": {}}

    from_gps = origin is not None
    if not from_gps:
        origin = region_coordinate(region)
    facilities = facilities_for_region(sido, district, FACILITY_LIMIT, origin, nearby_only=from_gps)
    place = (region_for_coordinate(origin) if from_gps else None) or (sido, district)
    environment = environment_for_region(*place)
    conditions = Conditions.read(environment)
    search = Search(
        district, canonical_sports(sports), available, max_travel, origin, from_gps, environment, conditions
    )

    rows, fallback_used = facility_rows(facilities, search), False
    if not rows:
        places = search_places(origin, region, search.sports)
        rows, fallback_used = fallback_rows(places, search), bool(places)
    rows = sorted(rows, key=_best_first)[:RESULT_LIMIT]
    attach_safety(rows, district)
    attach_live_operation(rows, LIVE_CHECK_LIMIT)
    rows.sort(key=_best_first)  # 휴무로 점수가 깎인 시설을 뒤로 보낸다
    return {
        "region": f"{sido} {district}",
        "facilities": facilities,
        "recommendations": rows,
        "environment": {**environment, "metrics": conditions.metrics()},
        "distance_source": "PostGIS 현재 위치 좌표" if from_gps else "지역 중심 좌표",
        "fallback_used": fallback_used,
        "operation_check": "추천 시점 상위 시설 공개 운영정보 확인",
    }
