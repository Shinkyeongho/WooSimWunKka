"""facility_processed 테이블에서 빈 칸이 있는 시설을 읽고, 확인한 값을 반영한다."""
from __future__ import annotations

import json

from django.db import connection, transaction

from ..common.database import fetch_rows

# 빈 칸인지 확인하는 열
CHECKED_COLUMNS = ("ftype_nm", "fcob_nm", "inout_gbn_nm", "faci_road_addr", "faci_addr", "faci_gfa")


def rows_with_blanks(limit: int) -> list[dict]:
    blank = " OR ".join(f"COALESCE(TRIM({column}), '') = ''" for column in CHECKED_COLUMNS)
    return fetch_rows(
        f"""
        SELECT faci_cd, faci_nm, ftype_nm, fcob_nm, inout_gbn_nm,
               faci_road_addr, faci_addr, faci_lat, faci_lot, faci_gfa
        FROM facility_processed
        WHERE {blank}
        ORDER BY faci_cd
        LIMIT %s
        """,
        [limit],
    )


def apply_report(report: list[dict]) -> int:
    """제안한 값이나 확인한 운영 문구가 있는 시설만 한 번에 반영하고, 바뀐 행 수를 돌려준다."""
    applied = 0
    with transaction.atomic(), connection.cursor() as cursor:
        for item in report:
            updates, evidence = item["suggested_fields"], item["web_evidence"]
            if not updates and not evidence.get("evidence"):
                continue
            enriched = json.dumps({"fields": list(updates), "web_evidence": evidence}, ensure_ascii=False)
            assignments = [f"{column} = %s" for column in updates]
            assignments += ["enriched_fields = %s", "enriched_at = NOW()", "enrichment_status = %s"]
            cursor.execute(
                f"UPDATE facility_processed SET {', '.join(assignments)} WHERE faci_cd = %s",
                [*updates.values(), enriched, "applied", item["faci_cd"]],
            )
            applied += cursor.rowcount
    return applied
