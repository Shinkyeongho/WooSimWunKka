"""빈 시설 데이터를 확인하고 외부 공개 정보로 보완하는 별도 명령.

기본값은 리포트만 생성한다. 실제 DB 반영은 명시적으로 --apply를 붙였을 때만 수행한다.
"""
from __future__ import annotations

import json

from django.core.management.base import BaseCommand

from frontend.common.env import load_env_file
from frontend.enrichment.facilities import CHECKED_COLUMNS, apply_report, rows_with_blanks
from frontend.enrichment.report import write_report
from frontend.enrichment.suggestions import find_place, is_blank, page_evidence, suggested_fields
from frontend.public_data.kakao import kakao_key

MAX_LIMIT = 5000


def inspect(row: dict, key: str, read_web: bool) -> dict:
    """시설 하나의 빈 칸, 채울 수 있는 값, 웹페이지에서 확인한 운영 문구."""
    place = find_place(row.get("faci_nm", ""), row.get("faci_road_addr") or row.get("faci_addr") or "", key)
    evidence = page_evidence(place.get("place_url", "")) if read_web else {}
    return {
        "faci_cd": row.get("faci_cd"),
        "facility_name": row.get("faci_nm"),
        "blank_fields": [column for column in CHECKED_COLUMNS if is_blank(row.get(column))],
        "suggested_fields": suggested_fields(row, place),
        "kakao_result": place,
        "web_evidence": evidence,
    }


class Command(BaseCommand):
    help = "facility_processed의 빈 필드를 외부 공개 정보로 확인하고 리포트를 생성합니다."

    def add_arguments(self, parser):
        parser.add_argument("--limit", type=int, default=100, help="확인할 빈 데이터 행 수")
        parser.add_argument("--apply", action="store_true", help="확인된 값 중 안전한 항목만 DB에 반영")
        parser.add_argument("--no-web", action="store_true", help="웹 페이지 확인을 생략")

    def handle(self, *args, **options):
        load_env_file(".env")
        key = kakao_key()
        rows = rows_with_blanks(max(1, min(options["limit"], MAX_LIMIT)))
        report = [inspect(row, key, read_web=not options["no_web"]) for row in rows]
        json_path, csv_path = write_report(report)
        applied = apply_report(report) if options["apply"] else 0
        self.stdout.write(self.style.SUCCESS(json.dumps({
            "checked": len(report),
            "applied": applied,
            "json": str(json_path),
            "csv": str(csv_path),
            "mode": "apply" if options["apply"] else "report-only",
        }, ensure_ascii=False, indent=2)))
