"""추천 후보에 AED와 안전점검 정보를 붙인다. 테이블이나 일치하는 기록이 없으면 '데이터 없음'으로 둔다."""
from __future__ import annotations

from ..common.coordinates import distance_km
from ..common.database import fetch_rows, first_existing_table

AED_TABLES = (("m3_processed", "aed"), ("processed", "aed"))
INSPECTION_TABLES = (
    ("m3_processed", "culture_sports_facility_safety_inspections"),
    ("processed", "culture_sports_facility_safety_inspections"),
)
AED_SQL = """
    SELECT "buildPlace" AS name, "buildAddress" AS address,
           "gugun" AS district, "wgs84Lat" AS latitude, "wgs84Lon" AS longitude
    FROM {table}
    WHERE "gugun" ILIKE %s
"""
INSPECTION_SQL = """
    SELECT "FCLTY_NM" AS name, "FCLTY_ROAD_NM_ADDR" AS address,
           "CMPTNC_SIGNGU_NM" AS district, "SAFECHK_GNRLZ_GRAD_NM" AS grade,
           "SAFECHK_DE" AS checked_at, "OPER_STATE_NM" AS operation_state
    FROM {table}
    WHERE "CMPTNC_SIGNGU_NM" ILIKE %s
"""


def unknown_safety() -> dict:
    return {
        "aed": {"status": "unavailable", "label": "확인 가능한 AED 데이터 없음"},
        "inspection": {"status": "unavailable", "label": "확인 가능한 안전점검 데이터 없음"},
    }


def _rows_in(district: str, sql: str, table: str | None) -> list[dict]:
    if not table:
        return []
    return fetch_rows(sql.format(table=table), (f"%{district.replace('구', '')}%",))


def _compact(value: object) -> str:
    """대소문자와 띄어쓰기 차이를 없앤 비교용 글자."""
    return "".join(str(value or "").lower().split())


def _nearest_aed(facility: dict, aed_rows: list[dict]) -> dict | None:
    """주소가 같으면 그 AED를, 아니면 가장 가까운 AED를 고른다."""
    address = _compact(facility.get("address"))
    point = (facility.get("latitude"), facility.get("longitude"))
    nearest = nearest_distance = None
    for aed in aed_rows:
        distance = distance_km(point, aed.get("latitude"), aed.get("longitude")) if all(point) else None
        same_address = address and _compact(aed.get("address")) in address
        if same_address or (distance is not None and (nearest_distance is None or distance < nearest_distance)):
            nearest, nearest_distance = aed, distance
    return nearest


def _matching_inspection(facility: dict, inspections: list[dict]) -> dict | None:
    """이름이 같거나, 점검 기록의 이름·주소가 시설 이름·주소에 들어 있는 첫 기록."""
    name, address = _compact(facility.get("name")), _compact(facility.get("address"))
    for inspection in inspections:
        checked_name, checked_address = _compact(inspection.get("name")), _compact(inspection.get("address"))
        if (
            checked_name == name
            or (checked_name and checked_name in name)
            or (checked_address and checked_address in address)
        ):
            return inspection
    return None


def _aed_info(aed: dict) -> dict:
    return {
        "status": "available",
        "label": f"AED 확인: {aed.get('name') or aed.get('address') or '시설 인근'}",
        "name": aed.get("name") or "",
        "address": aed.get("address") or "",
    }


def _inspection_info(inspection: dict) -> dict:
    grade = inspection.get("grade") or "등급 확인 필요"
    checked_at = str(inspection.get("checked_at") or "점검일 확인 필요")
    return {
        "status": "available",
        "label": f"안전점검 {grade} · {checked_at[:10]}",
        "grade": grade,
        "checked_at": checked_at,
        "operation_state": inspection.get("operation_state") or "",
    }


def attach_safety(rows: list[dict], district: str) -> None:
    if not rows:
        return
    aed_table, inspection_table = first_existing_table(*AED_TABLES), first_existing_table(*INSPECTION_TABLES)
    aed_rows = _rows_in(district, AED_SQL, aed_table)
    inspections = _rows_in(district, INSPECTION_SQL, inspection_table)
    for row in rows:
        safety = unknown_safety()
        aed, inspection = _nearest_aed(row, aed_rows), _matching_inspection(row, inspections)
        if aed:
            safety["aed"] = _aed_info(aed)
        if inspection:
            safety["inspection"] = _inspection_info(inspection)
        row["safety"] = safety
