"""시설 보완 결과를 output/facility_enrichment 폴더에 JSON과 CSV로 남긴다."""
from __future__ import annotations

import csv
import json
from datetime import datetime, timezone
from pathlib import Path

COLUMNS = ("faci_cd", "facility_name", "blank_fields", "suggested_fields", "web_status")


def write_report(report: list[dict]) -> tuple[Path, Path]:
    folder = Path("output") / "facility_enrichment"
    folder.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    json_path, csv_path = folder / f"report_{stamp}.json", folder / f"report_{stamp}.csv"
    json_path.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    with csv_path.open("w", encoding="utf-8-sig", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=COLUMNS)
        writer.writeheader()
        for item in report:
            writer.writerow({
                "faci_cd": item["faci_cd"],
                "facility_name": item["facility_name"],
                "blank_fields": ", ".join(item["blank_fields"]),
                "suggested_fields": json.dumps(item["suggested_fields"], ensure_ascii=False),
                "web_status": item["web_evidence"].get("status", "not_requested"),
            })
    return json_path, csv_path
