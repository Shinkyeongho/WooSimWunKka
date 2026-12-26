"""기상청 + 에어코리아 + 전국체육시설 API 확인용 수집기.

DB를 만들지 않고 API 원문과 정규화 결과를 JSON/CSV로 저장한다.
실행: python frontend/collector.py --region "서울특별시 관악구" --limit 50
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent))

from frontend.public_data.collect import add_source_arguments, collect_sources, write_results  # noqa: E402
from frontend.public_data.web_pages import web_evidence  # noqa: E402

try:
    from dotenv import load_dotenv
except ModuleNotFoundError:
    # python-dotenv가 설치되지 않은 환경에서도 수집기를 실행할 수 있게 한다.
    from frontend.common.env import load_env_file as load_dotenv

OUT = ROOT / "output"
WAIT_BETWEEN_PAGES = 0.4
COLUMNS = [
    "facility_name", "facility_type", "address", "city", "district",
    "phone", "homepage", "latitude", "longitude", "web_status", "web_evidence",
]


def add_web_evidence(facilities: list[dict], enabled: bool) -> None:
    for row in facilities:
        row["web_status"] = "not_requested"
        row["web_evidence"] = ""
        if enabled and row["homepage"]:
            evidence = web_evidence(row["homepage"])
            row["web_status"] = evidence.get("status", "")
            row["web_evidence"] = " | ".join(evidence.get("evidence", []))
            time.sleep(WAIT_BETWEEN_PAGES)


def main() -> None:
    load_dotenv(ROOT / ".env")
    parser = argparse.ArgumentParser()
    add_source_arguments(parser)
    parser.add_argument("--enrich-web", action="store_true")
    args = parser.parse_args()

    started = datetime.now(timezone.utc).isoformat()
    collected = collect_sources(args)
    facilities = collected.facilities
    add_web_evidence(facilities, args.enrich_web)
    payload = {
        "collected_at": started, "region": args.region,
        "raw": collected.raw, "facilities": facilities, "errors": collected.errors,
    }
    write_results(OUT, payload, [{column: row.get(column, "") for column in COLUMNS} for row in facilities], COLUMNS)
    print(json.dumps({
        "facility_count": len(facilities), "errors": collected.errors,
        "json": str(OUT / "latest.json"), "csv": str(OUT / "facilities.csv"),
    }, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
