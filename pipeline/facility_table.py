"""품질 확인을 통과한 시설을 processed.facility_pipeline에 통째로 바꿔 넣는다."""
from __future__ import annotations

import os
from datetime import datetime, timezone

TABLE = "processed.facility_pipeline"
# 시설 열 이름 → 자료형. 수집 시각(collected_at)은 따로 붙인다.
COLUMNS = {
    "facility_name": "text NOT NULL",
    "facility_type": "text",
    "address": "text",
    "city": "text",
    "district": "text",
    "phone": "text",
    "homepage": "text",
    "latitude": "double precision",
    "longitude": "double precision",
    "indoor_outdoor": "text",
}
COORDINATES = ("latitude", "longitude")


def _values(row: dict, collected_at: str) -> tuple:
    """좌표가 비어 있으면 NULL, 다른 열이 비어 있으면 빈 글자로 넣는다."""
    values = [(row.get(name) or None) if name in COORDINATES else row.get(name, "") for name in COLUMNS]
    return (*values, collected_at)


def load_postgres(rows: list[dict]) -> int:
    import psycopg

    database_url = os.getenv("DATABASE_URL", "").strip()
    if not database_url:
        raise RuntimeError("--load-db를 사용하려면 DATABASE_URL이 필요합니다.")
    definitions = ", ".join(f"{name} {kind}" for name, kind in COLUMNS.items())
    with psycopg.connect(database_url) as conn:
        with conn.cursor() as cur:
            cur.execute("CREATE SCHEMA IF NOT EXISTS processed")
            cur.execute(f"CREATE TABLE IF NOT EXISTS {TABLE} ({definitions}, collected_at timestamptz NOT NULL)")
            cur.execute(f"TRUNCATE {TABLE}")
            with cur.copy(f"COPY {TABLE} ({', '.join(COLUMNS)}, collected_at) FROM STDIN") as copy:
                now = datetime.now(timezone.utc).isoformat()
                for row in rows:
                    copy.write_row(_values(row, now))
        conn.commit()
    return len(rows)
