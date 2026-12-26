"""에어코리아 대기질. 측정소 이름, 시도와 시군구, 좌표의 세 가지 방법으로 찾는다."""
from __future__ import annotations

import requests

from .http import first_value, get_json, items_from_response, service_key
from .regions import short_sido

MEASURE = "https://apis.data.go.kr/B552584/ArpltnInforInqireSvc"
STATIONS = "https://apis.data.go.kr/B552584/MsrstnInfoInqireSvc"
DISTRICT_SUFFIXES = ("구", "군", "시")


def _params(**more) -> dict:
    # 최신 측정값만 필요하므로 큰 페이지를 요청하지 않는다. 100건 요청은 게이트웨이에서 504가 날 수 있다.
    return {"serviceKey": service_key("AIRKOREA_SERVICE_KEY"), "returnType": "json", "numOfRows": 10, "pageNo": 1, **more}


def _station_candidates(station: str) -> list[str]:
    """'독산역'처럼 입력해도 '독산'과 행정구역 이름을 차례로 시도한다."""
    candidates = [station]
    simplified = station.replace("역", "").strip()
    if simplified and simplified not in candidates:
        candidates.append(simplified)
    for token in reversed(station.split()):
        if token.endswith(DISTRICT_SUFFIXES) and token not in candidates:
            candidates.append(token)
    return candidates


def fetch_air(station: str) -> dict:
    """측정소 이름으로 PM10·PM2.5 실측값을 찾는다. 별도 권한이 필요한 측정소 목록 API는 부르지 않는다."""
    common = _params()
    measurements = last_error = None
    selected = station
    for candidate in _station_candidates(station):
        try:
            measurements = get_json(
                f"{MEASURE}/getMsrstnAcctoRltmMesureDnsty",
                {**common, "stationName": candidate, "dataTerm": "DAILY", "ver": "1.3"},
            )
        except requests.RequestException as exc:
            last_error = exc
            continue
        if items_from_response(measurements):
            selected = candidate
            break
    if measurements is None and last_error:
        raise last_error
    return {"station_list": None, "measurements": measurements, "request_station": selected}


def fetch_air_nearby(sido: str, district: str) -> dict:
    """시군구 이름의 측정소를 먼저 찾고, 없으면 시도 목록에서 이름이 가까운 측정소를 고른다."""
    # 에어코리아는 구 단위 측정소명이 대부분 행정구역명과 같으므로
    # 먼저 직접 조회한다. 이 요청이 가장 빠르고 안정적이다.
    direct_error = None
    if district:
        try:
            direct = fetch_air(district)
            if items_from_response(direct.get("measurements", {})):
                return {**direct, "source": "행정구역 대표 측정소 자동 선택"}
        except requests.RequestException as exc:
            direct_error = exc
    try:
        data = get_json(f"{MEASURE}/getCtprvnRltmMesureDnsty", _params(sidoName=short_sido(sido), ver="1.3"))
    except requests.RequestException:
        if direct_error:
            raise direct_error
        raise
    rows = items_from_response(data)
    selected = next((row for row in rows if district in str(row.get("stationName", ""))), rows[0] if rows else None)
    return {
        "station_list": None,
        "measurements": {"response": {"body": {"items": [selected] if selected else []}}},
        "request_station": selected.get("stationName") if selected else None,
        "source": "시도별 실시간 측정정보",
    }


def fetch_air_nearest(lat: float, lng: float, sido: str, district: str) -> dict:
    """좌표 기준 근접 측정소를 우선 사용하고, 권한/좌표 변환 실패 시 지역 방식으로 대체한다."""
    try:
        from pyproj import Transformer
        tm_x, tm_y = Transformer.from_crs("EPSG:4326", "EPSG:2097", always_xy=True).transform(lng, lat)
        rows = items_from_response(get_json(f"{STATIONS}/getNearbyMsrstnList", _params(tmX=tm_x, tmY=tm_y)))
        station = first_value(rows[0], "stationName") if rows else ""
        if station:
            return {**fetch_air(station), "source": "좌표 기준 근접 측정소 자동 선택", "distance_km": rows[0].get("tm")}
    except (ImportError, requests.RequestException, RuntimeError, ValueError, TypeError):
        pass
    return fetch_air_nearby(sido, district)
