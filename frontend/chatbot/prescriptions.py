"""질문에 맞는 국민체력100 운동처방 기록을 찾아 챗봇이 근거로 쓸 만큼만 간추린다."""
from __future__ import annotations

import re
from collections import Counter
from dataclasses import dataclass
from typing import Any

from ..common.database import fetch_rows, first_existing_table
from .keywords import EXERCISE_COACH_KEYWORDS, SAFETY_KEYWORDS, exercise_search_terms, mentions

SCHEMA = "m3_processed"
MAX_ROWS_PER_TABLE = 50
MAX_COMMON_EXERCISES = 10
MAX_RECORDS = 8
MAX_PRESCRIPTION_LENGTH = 500


@dataclass(frozen=True)
class PrescriptionTable:
    name: str
    columns: str
    has_region: bool


TABLES = (
    PrescriptionTable(
        "culture_fitness_measurement_prescriptions",
        '"AGE_FLAG_NM" AS age_group, "MESURE_PLACE_FLAG_NM" AS place, "MVM_PRSCRPTN_CN" AS prescription,'
        ' "MESURE_DE" AS measured_at, "SEXDSTN_FLAG_CD" AS sex_code',
        has_region=False,
    ),
    PrescriptionTable(
        "culture_location_fitness_measurement_prescriptions",
        '"AGRDE_FLAG_NM" AS age_group, "CTPRVN_NM" AS province, "GUGUN_NM" AS district,'
        ' "MESURE_IEM_001_VALUE" AS measure_1, "MVM_PRSCRPTN_CN" AS prescription, "MESURE_DE" AS measured_at',
        has_region=True,
    ),
)


def region_text(client_context: dict[str, Any]) -> str:
    return " ".join(value for value in (client_context.get("province"), client_context.get("district")) if value).strip()


def _find(table: PrescriptionTable, sql_name: str, message: str, client_context: dict[str, Any]) -> list[dict[str, Any]]:
    terms = exercise_search_terms(message)
    condition = " OR ".join(['"MVM_PRSCRPTN_CN" ILIKE %s'] * len(terms))
    params = [f"%{term}%" for term in terms]
    region = region_text(client_context).replace("특별시", "").replace("광역시", "").strip()
    if table.has_region and region:
        condition = f'({condition}) AND ("CTPRVN_NM" ILIKE %s OR "GUGUN_NM" ILIKE %s)'
        params += [f"%{region}%", f"%{client_context.get('district', '')}%"]
    return fetch_rows(
        f"""
        SELECT {table.columns}
        FROM {sql_name}
        WHERE {condition}
          AND COALESCE("needs_review", false) = false
        ORDER BY "MESURE_DE" DESC NULLS LAST
        LIMIT {MAX_ROWS_PER_TABLE}
        """,
        params,
    )


def _text(record: dict[str, Any]) -> str:
    return str(record.get("prescription") or "")


def _common_exercises(records: list[dict[str, Any]]) -> list[str]:
    """두 번 이상 나온 운동. 한 사람의 처방에만 기대지 않기 위해 여러 기록에서 센다."""
    counts: Counter[str] = Counter()
    for record in records:
        for part in re.split(r"[,/]|루틴프로그램", _text(record)):
            exercise = re.sub(r"^(준비운동|본운동|정리운동)\s*[:：]?", "", part.strip()).strip()
            if len(exercise) >= 2:
                counts[exercise] += 1
    ranked = sorted(counts.items(), key=lambda item: (-item[1], item[0]))
    return [exercise for exercise, count in ranked if count >= 2][:MAX_COMMON_EXERCISES]


def _distinct(records: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """처방 내용이 같은 기록은 처음 것만 남긴다."""
    by_text: dict[str, dict[str, Any]] = {}
    for record in records:
        text = _text(record).strip()
        if text:
            by_text.setdefault(text, record)
    return list(by_text.values())


def _shortened(record: dict[str, Any]) -> dict[str, Any]:
    return {**record, "prescription": str(record["prescription"])[:MAX_PRESCRIPTION_LENGTH]}


def _confidence(count: int) -> str:
    return "high" if count >= 10 else "medium" if count >= 3 else "low"


def prescription_context(message: str, client_context: dict[str, Any]) -> dict[str, Any] | None:
    """운동 방법을 묻는 질문이 아니면 None. 아픈 곳이 있으면 처방을 찾지 않는다."""
    if not mentions(message, EXERCISE_COACH_KEYWORDS):
        return None
    if mentions(message, SAFETY_KEYWORDS):
        return {
            "status": "safety_alert",
            "message": "통증·부상·어지러움·호흡곤란·흉통 등 위험 신호가 감지되어 운동처방 추천을 중단해야 함",
            "records": [],
        }
    existing = [(table, first_existing_table((SCHEMA, table.name))) for table in TABLES]
    records = [
        record for table, sql_name in existing if sql_name
        for record in _find(table, sql_name, message, client_context)
    ]
    if not records:
        return {
            "status": "no_matching_prescription",
            "message": "질문 조건과 일치하는 운동처방 데이터가 없어 일반적인 저강도 안내만 가능함",
            "matched_count": 0,
            "confidence": "none",
            "common_exercises": [],
            "records": [],
        }
    distinct = _distinct(records)
    return {
        "status": "matched",
        "source": "m3_processed 운동처방 데이터",
        "matched_count": len(records),
        "unique_prescription_count": len(distinct),
        "confidence": _confidence(len(records)),
        "common_exercises": _common_exercises(records),
        "selection_method": "조건 일치 후보를 전체 데이터에서 검색한 뒤 반복 처방과 공통 운동을 집계",
        "records": [_shortened(record) for record in distinct[:MAX_RECORDS]],
    }
