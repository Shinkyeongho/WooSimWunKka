"""전국체육시설 API. 응답의 열 이름을 이 서비스에서 쓰는 이름으로 맞춘다."""
from __future__ import annotations

import os

from .http import first_value, get_json, items_from_response, service_key

# 우리 열 이름 → 원본에서 찾아볼 이름(앞에 있는 것부터)
SOURCE_COLUMNS = {
    "facility_name": ("faciNm", "시설명", "체육시설명", "facilityName"),
    "facility_type": ("ftype_nm", "faci_gb_nm", "ftypeNm", "시설유형명", "시설구분명", "업종명"),
    "address": ("faciRoadAddr", "faciRoadAddr1", "도로명주소", "소재지도로명주소", "faciAddr"),
    "city": ("cpNm", "시도명", "sidoNm"),
    "district": ("cpbNm", "시군구명", "sigunguNm"),
    "phone": ("faciTel", "전화번호", "연락처"),
    "homepage": ("faciHomePage", "홈페이지", "homepage", "url"),
    "latitude": ("faci_lat", "faciPointY", "위도", "lat"),
    "longitude": ("faci_lot", "faciPointX", "경도", "lon", "lng"),
    "indoor_outdoor": ("inout_gbn_nm", "실내외구분", "indoorOutdoor"),
}


def fetch_facilities(region: str, limit: int) -> dict:
    url = os.getenv("FACILITY_API_URL", "").strip()
    if not url:
        raise RuntimeError(".env에 FACILITY_API_URL을 입력하세요.")
    parts = region.split()
    sido = parts[0] if parts else region
    sigungu = parts[-1] if len(parts) > 1 else ""
    # 이 API의 응답 형식 파라미터명은 type이 아니라 resultType이다.
    params = {
        "serviceKey": service_key("FACILITY_SERVICE_KEY"),
        "pageNo": 1,
        "numOfRows": limit,
        "resultType": "json",
        "sidoNm": sido,
    }
    if sigungu:
        params["sigunguNm"] = sigungu
    data = get_json(url, params)
    # API가 지역 파라미터를 무시하는 경우가 있어 응답 원문 기준으로 한 번 더 필터링한다.
    rows = items_from_response(data)
    if sigungu:
        rows = [
            row for row in rows
            if row.get("addr_ctpv_nm") == sido and sigungu in str(row.get("addr_cpb_nm", ""))
        ]
    if isinstance(data.get("response"), dict) and isinstance(data["response"].get("body"), dict):
        data["response"]["body"]["items"] = {"item": rows, "totalCount": len(rows)}
    return {"data": data, "request_url": url, "request_region": region}


def normalize_facilities(data: dict) -> list[dict]:
    return [
        {**{ours: first_value(row, *theirs) for ours, theirs in SOURCE_COLUMNS.items()}, "source_row": row}
        for row in items_from_response(data["data"])
    ]
