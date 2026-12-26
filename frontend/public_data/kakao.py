"""카카오 로컬 API. 주소·좌표·장소 검색이 모두 이 함수 하나로 나간다."""
from __future__ import annotations

import os

import requests

BASE = "https://dapi.kakao.com/v2/local"
ADDRESS = "search/address"
KEYWORD = "search/keyword"
REGION_CODE = "geo/coord2regioncode"


def kakao_key() -> str:
    """키가 없으면 빈 글자. 부르는 쪽에서 카카오 없이 진행할지 정한다."""
    return os.getenv("KAKAO_REST_API_KEY", "").strip()


def kakao_documents(api: str, params: dict, *, key: str, timeout: int) -> list[dict]:
    """검색 결과 목록. 요청이 실패하면 requests 오류를 그대로 낸다."""
    response = requests.get(
        f"{BASE}/{api}.json", headers={"Authorization": f"KakaoAK {key}"}, params=params, timeout=timeout
    )
    response.raise_for_status()
    return response.json().get("documents") or []
