"""공공데이터포털 API를 부르는 공통 방법: 키 읽기, 다시 시도, 응답에서 목록 꺼내기."""
from __future__ import annotations

import os
import time
import urllib.parse

import requests

TIMEOUT = 20
RETRY_STATUS = (502, 503, 504)
RETRY_WAITS = (1.5, 3.0, None)  # 다시 부르기 전에 기다리는 초. None은 마지막 시도
HEADERS = {"User-Agent": "ActivityDataCollector/0.1 (+public-data-test)"}


def service_key(name: str) -> str:
    value = os.getenv(name, "").strip()
    if not value:
        raise RuntimeError(f".env에 {name}을(를) 입력하세요.")
    # 공공데이터포털에서 복사한 Encoding 키가 들어온 경우에도
    # requests params에서 이중 인코딩(%252B)이 발생하지 않도록 한 번만 복원한다.
    # 권장 값은 공공데이터포털의 일반 인증키(Decoding)이다.
    if "%" in value:
        value = urllib.parse.unquote(value)
    return value


def get_json(url: str, params: dict) -> dict:
    """서버가 잠시 막혔거나 연결이 끊기면 간격을 늘려 가며 세 번까지 부른다."""
    for wait in RETRY_WAITS:
        last = wait is None
        try:
            response = requests.get(url, params=params, headers=HEADERS, timeout=TIMEOUT)
            if last or response.status_code not in RETRY_STATUS:
                response.raise_for_status()
                return _json_or_error(response)
        except requests.RequestException:
            if last:
                raise
        time.sleep(wait)


def _json_or_error(response: requests.Response) -> dict:
    try:
        return response.json()
    except ValueError as exc:
        raise RuntimeError(f"JSON 응답이 아닙니다: {response.url}\n{response.text[:500]}") from exc


def items_from_response(data: dict) -> list[dict]:
    """response > body > items > item 구조에서 있는 만큼 들어가 목록을 꺼낸다."""
    node = data
    for name in ("response", "body", "items"):
        if isinstance(node, dict) and name in node:
            node = node[name]
    if isinstance(node, dict) and "item" in node:
        node = node["item"]
    if isinstance(node, dict):
        return [node]
    return node if isinstance(node, list) else []


def first_value(row: dict, *names: str) -> str:
    """기관마다 다른 열 이름 중 값이 있는 첫 번째를 쓴다."""
    for name in names:
        if row.get(name) not in (None, ""):
            return str(row[name])
    return ""
