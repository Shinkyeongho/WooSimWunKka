"""모델이 없는 공공데이터 테이블을 SQL로 읽을 때 쓰는 공통 함수."""
from __future__ import annotations

from collections.abc import Sequence

from django.db import connection


def fetch_rows(sql: str, params: Sequence = ()) -> list[dict]:
    with connection.cursor() as cursor:
        cursor.execute(sql, params)
        columns = [column[0] for column in cursor.description]
        return [dict(zip(columns, row)) for row in cursor.fetchall()]


def first_existing_table(*candidates: tuple[str, str]) -> str | None:
    """(스키마, 테이블) 후보 중 연결된 DB에 있는 첫 번째를 SQL에 넣을 이름으로 돌려준다."""
    for schema, table in candidates:
        rows = fetch_rows("SELECT to_regclass(%s) IS NOT NULL AS exists", (f"{schema}.{table}",))
        if rows and rows[0].get("exists"):
            return f'"{schema}"."{table}"'
    return None
