"""적재 전에 확인하는 품질 규칙: 필수값, 중복, 좌표 범위."""
from __future__ import annotations

PASSED = "CHECK_PASSED"
FAILED = "CHECK_FAILED"
REQUIRED = ("facility_name", "address", "city", "district")
COORDINATE_LIMITS = {"latitude": 90, "longitude": 180}


def _invalid_coordinates(row: dict) -> int:
    count = 0
    try:
        for name, limit in COORDINATE_LIMITS.items():
            if row.get(name) and not -limit <= float(row[name]) <= limit:
                count += 1
    except (TypeError, ValueError):
        count += 1
    return count


def quality_check(rows: list[dict]) -> dict:
    counts = {
        "missing_required": sum(any(not str(row.get(name, "")).strip() for name in REQUIRED) for row in rows),
        "duplicate_keys": len(rows) - len({(row.get("facility_name", ""), row.get("address", "")) for row in rows}),
        "invalid_coordinates": sum(_invalid_coordinates(row) for row in rows),
    }
    return {**counts, "status": FAILED if any(counts.values()) else PASSED}
