"""시설 찾기: 팀 DB → 예전 테이블 → 백업 CSV 순서로 본다."""
from __future__ import annotations

import csv
import json
from dataclasses import dataclass
from pathlib import Path

from django.conf import settings

from ..common.coordinates import Origin
from ..common.database import fetch_rows, first_existing_table

PROCESSED_TABLES = (("m3_processed", "facility"), ("processed", "facility"), ("public", "facility_processed"))
BACKUP_CSV = "facility_processed.csv"
NEARBY_LIMIT = 2000
COLUMNS = "faci_nm, ftype_nm, fcob_nm, cp_nm, cpb_nm, faci_road_addr, faci_addr, faci_lat, faci_lot"
IN_REGION = "trim(cp_nm) = trim(%s) AND trim(cpb_nm) = trim(%s)"


@dataclass(frozen=True)
class FacilityTable:
    """같은 시설 정보를 담았지만 열의 모양이 다른 테이블을 같은 방법으로 읽기 위한 설명."""
    name: str
    source: str
    enriched: str  # 외부 정보로 보완한 내용이 든 열
    point: str  # 시설 좌표. PostGIS Point는 (경도, 위도) 순서다
    valid_point: str  # 거리를 잴 수 있는 행의 조건
    keep_without_point: bool  # 지역으로 찾을 때 좌표가 없는 시설도 거리 없이 보여줄지


def processed_table(name: str) -> FacilityTable:
    """좌표가 숫자인 정제 테이블."""
    return FacilityTable(
        name=name,
        source=f"DB:{name.replace(chr(34), '')}",
        enriched="NULL::text AS enriched_fields",
        point="faci_lot, faci_lat",
        valid_point="faci_lat BETWEEN -90 AND 90 AND faci_lot BETWEEN -180 AND 180",
        keep_without_point=False,
    )


# 좌표가 글자인 예전 테이블. 숫자 모양인 좌표만 숫자로 바꿔 쓴다.
LEGACY_TABLE = FacilityTable(
    name="facility_processed",
    source="DB:facility_processed",
    enriched="enriched_fields",
    point="faci_lot::double precision, faci_lat::double precision",
    valid_point=r"trim(faci_lat) ~ '^-?[0-9]+(\.[0-9]+)?$' AND trim(faci_lot) ~ '^-?[0-9]+(\.[0-9]+)?$'",
    keep_without_point=True,
)


def _distance(table: FacilityTable) -> str:
    return (
        "ST_Distance( ST_SetSRID(ST_MakePoint(%s, %s), 4326)::geography,"
        f" ST_SetSRID(ST_MakePoint({table.point}), 4326)::geography ) / 1000.0"
    )


def _search(table: FacilityTable, sido: str, district: str, limit: int, origin: Origin | None, nearby_only: bool) -> list[dict]:
    """좌표가 있으면 가까운 순서, 없으면 이름 순서로 찾는다."""
    select = f"SELECT {COLUMNS}, {table.enriched}"
    if origin is None:
        return fetch_rows(
            f"{select} FROM {table.name} WHERE {IN_REGION} ORDER BY faci_nm LIMIT %s",
            (sido, district, limit),
        )
    point = (origin[1], origin[0])
    if nearby_only:
        # 실제 GPS 위치를 받은 경우에는 로그인 지역에 한정하지 않고 전국 시설 중 가까운 시설을 찾는다.
        return fetch_rows(
            f"{select}, {_distance(table)} AS db_distance_km FROM {table.name}"
            f" WHERE {table.valid_point} ORDER BY db_distance_km, faci_nm LIMIT %s",
            (*point, max(limit, NEARBY_LIMIT)),
        )
    distance, where = _distance(table), f"{IN_REGION} AND {table.valid_point}"
    if table.keep_without_point:
        distance, where = f"CASE WHEN {table.valid_point} THEN {distance} ELSE NULL END", IN_REGION
    return fetch_rows(
        f"{select}, {distance} AS db_distance_km FROM {table.name}"
        f" WHERE {where} ORDER BY db_distance_km NULLS LAST, faci_nm LIMIT %s",
        (*point, sido, district, limit),
    )


def _web_notice(row: dict) -> tuple[str, str]:
    """미리 확인해 둔 (운영 문구, 웹페이지 주소)."""
    try:
        evidence = json.loads(row.get("enriched_fields") or "{}").get("web_evidence") or {}
        return " / ".join(evidence.get("evidence") or [])[:300], evidence.get("url", "")
    except (TypeError, ValueError, AttributeError):
        return "", ""


def _facility(row: dict, source: str) -> dict:
    notice, homepage = _web_notice(row)
    return {
        "facility_name": row.get("faci_nm") or "시설명 미등록",
        "facility_type": row.get("ftype_nm") or row.get("fcob_nm") or "운동 시설",
        "address": row.get("faci_road_addr") or row.get("faci_addr") or "",
        "city": row.get("cp_nm") or "",
        "district": row.get("cpb_nm") or "",
        "latitude": row.get("faci_lat") or "",
        "longitude": row.get("faci_lot") or "",
        "homepage": homepage,
        "hours": "",
        "source": source,
        "db_distance_km": row.get("db_distance_km"),
        "operation_notice": notice,
    }


def _from_backup(sido: str, district: str, limit: int) -> list[dict]:
    backup = Path(settings.BASE_DIR) / "frontend" / "db_backup" / BACKUP_CSV
    if not backup.exists():
        return []
    result = []
    with backup.open(encoding="utf-8-sig", newline="") as file:
        for row in csv.DictReader(file):
            if row.get("cp_nm", "").strip() != sido or row.get("cpb_nm", "").strip() != district:
                continue
            result.append(_facility(row, f"DB_BACKUP:{BACKUP_CSV}"))
            if len(result) >= limit:
                break
    return result


def facilities_for_region(
    sido: str,
    district: str,
    limit: int = 1000,
    origin: Origin | None = None,
    nearby_only: bool = False,
) -> list[dict]:
    """시도와 시군구가 모두 일치하는 시설. nearby_only면 지역과 관계없이 origin에서 가까운 시설."""
    name = first_existing_table(*PROCESSED_TABLES)
    tables = [processed_table(name), LEGACY_TABLE] if name else [LEGACY_TABLE]
    for table in tables:
        rows = _search(table, sido, district, limit, origin, nearby_only)
        if rows:
            return [_facility(row, table.source) for row in rows]
    return _from_backup(sido, district, limit)
