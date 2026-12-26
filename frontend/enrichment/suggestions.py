"""비어 있는 시설 정보를 카카오 장소 검색과 공개 웹페이지에서 찾아본다."""
from __future__ import annotations

import urllib.parse

import requests

from ..public_data.kakao import KEYWORD, kakao_documents
from ..public_data.web_pages import PageReader, allowed_by_robots, read_notices

READER = PageReader(
    user_agent="ActivityDataCollector/0.2 (+facility-enrichment-report)",
    timeout=8,
    words=("휴관", "휴무", "운영시간", "운영 시간", "공사", "점검", "임시", "이용제한", "이용 제한", "예약"),
)
# 카카오 장소 검색 결과에서 가져오는 값: 우리 이름 → 카카오 이름
PLACE_FIELDS = {
    "place_name": "place_name",
    "category_name": "category_name",
    "road_address_name": "road_address_name",
    "address_name": "address_name",
    "latitude": "y",
    "longitude": "x",
    "place_url": "place_url",
}
# 채울 수 있는 빈 열 → (카카오 값의 이름, 값을 다듬는 방법)
FILLABLE = {
    "faci_road_addr": ("road_address_name", str),
    "faci_addr": ("address_name", str),
    "ftype_nm": ("category_name", lambda category: category.split(" > ")[-1]),
}


def is_blank(value: object) -> bool:
    return value is None or not str(value).strip()


def find_place(name: str, address: str, key: str) -> dict:
    query = " ".join(part for part in (name, address) if part).strip()
    if not query or not key:
        return {}
    try:
        documents = kakao_documents(KEYWORD, {"query": query, "size": 5, "sort": "accuracy"}, key=key, timeout=5)
        return {ours: documents[0].get(theirs, "") for ours, theirs in PLACE_FIELDS.items()} if documents else {}
    except (requests.RequestException, ValueError, TypeError):
        return {}


def page_evidence(url: str) -> dict:
    """robots.txt를 확인한 뒤 공개 페이지에서 운영 관련 문구만 추출한다."""
    if not url:
        return {"status": "no_url", "evidence": []}
    if urllib.parse.urlparse(url).scheme not in {"http", "https"}:
        return {"status": "invalid_url", "evidence": []}
    try:
        if not allowed_by_robots(url, READER.user_agent):
            return {"status": "blocked_by_robots", "url": url, "evidence": []}
        return read_notices(url, READER)
    except requests.RequestException as exc:
        return {"status": "request_failed", "url": url, "error": str(exc), "evidence": []}


def suggested_fields(row: dict, place: dict) -> dict:
    return {
        column: clean(place[source])
        for column, (source, clean) in FILLABLE.items()
        if is_blank(row.get(column)) and place.get(source)
    }
