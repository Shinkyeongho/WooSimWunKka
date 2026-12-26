"""Run collection, normalization, quality checks, and optional PostgreSQL load."""
from __future__ import annotations

import argparse
import json
import sys
import uuid
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from frontend.public_data.collect import Collected, add_source_arguments, collect_sources, write_results  # noqa: E402
from frontend.public_data.http import items_from_response  # noqa: E402
from pipeline.facility_table import COLUMNS, load_postgres  # noqa: E402
from pipeline.quality import FAILED, PASSED, quality_check  # noqa: E402


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    add_source_arguments(parser)
    parser.add_argument("--load-db", action="store_true")
    return parser.parse_args()


def check(collected: Collected) -> dict:
    """품질 규칙을 통과해도 수집에 실패한 곳이 있으면 통과로 보지 않는다."""
    quality = quality_check(collected.facilities)
    if collected.errors:
        quality["status"] = FAILED
        quality["source_errors"] = sorted(collected.errors)
    return quality


def load_if_passed(rows: list[dict], status: str, requested: bool) -> tuple[int, str]:
    if not requested:
        return 0, "skipped"
    if status != PASSED:
        return 0, "blocked_by_quality_check"
    return load_postgres(rows), "loaded"


def append_log(log: dict) -> None:
    folder = ROOT / "logs"
    folder.mkdir(exist_ok=True)
    with (folder / f"pipeline-{datetime.now():%Y%m%d}.jsonl").open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(log, ensure_ascii=False) + "\n")


def main() -> int:
    args = parse_args()
    started = utc_now()
    run_id = f"{datetime.now(timezone.utc):%Y%m%dT%H%M%SZ}-{uuid.uuid4().hex[:8]}"

    collected = collect_sources(args)
    rows, errors = collected.facilities, collected.errors
    quality = check(collected)
    payload = {
        "run_id": run_id, "collected_at": started, "region": args.region,
        "raw": collected.raw, "facilities": rows, "quality": quality, "errors": errors,
    }
    write_results(ROOT / "output", payload, rows, list(COLUMNS))
    loaded, load_status = load_if_passed(rows, quality["status"], args.load_db)

    source_rows = [] if "facilities" in errors else items_from_response(collected.raw["facilities"].get("data", {}))
    log = {
        "run_id": run_id, "started_at": started, "finished_at": utc_now(), "region": args.region,
        "collected_count": len(source_rows), "normalized_count": len(rows), "loaded_count": loaded,
        "quality_status": quality["status"], "load_status": load_status, "errors": errors,
    }
    append_log(log)
    print(json.dumps(log, ensure_ascii=False, indent=2))
    return 0 if quality["status"] == PASSED else 2


if __name__ == "__main__":
    raise SystemExit(main())
