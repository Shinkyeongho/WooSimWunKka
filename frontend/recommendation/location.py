"""지역 이름과 좌표를 카카오 API로 서로 바꾼다. 실패하면 None."""
from __future__ import annotations

import requests

from ..common.coordinates import Origin
from ..public_data.kakao import ADDRESS, REGION_CODE, kakao_documents, kakao_key

_FAILURES = (KeyError, TypeError, ValueError, requests.RequestException)


def region_coordinate(region: str) -> Origin | None:
    key = kakao_key()
    if not key:
        return None
    try:
        documents = kakao_documents(ADDRESS, {"query": region, "size": 1}, key=key, timeout=8)
        return (float(documents[0]["y"]), float(documents[0]["x"])) if documents and documents[0] else None
    except _FAILURES:
        return None


def region_for_coordinate(origin: Origin) -> tuple[str, str] | None:
    """현재 위치의 행정구역 이름. 환경 DB는 이 이름으로 찾는다."""
    key = kakao_key()
    if not key:
        return None
    try:
        documents = kakao_documents(REGION_CODE, {"x": origin[1], "y": origin[0]}, key=key, timeout=5)
        row = next((item for item in documents if item.get("region_type") == "H"), documents[0] if documents else None)
        return (row.get("region_1depth_name", ""), row.get("region_2depth_name", "")) if row else None
    except _FAILURES:
        return None
