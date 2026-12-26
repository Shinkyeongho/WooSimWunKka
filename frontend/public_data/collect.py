"""시설·날씨·대기질을 한 번에 모으고 파일로 남기는 공통 순서. 수집 명령과 파이프라인이 함께 쓴다."""
from __future__ import annotations

import argparse
import csv
import json
import os
from dataclasses import dataclass, field
from pathlib import Path

from .air import fetch_air
from .facilities import fetch_facilities, normalize_facilities
from .weather import fetch_weather, grid_from_env


@dataclass
class Collected:
    raw: dict = field(default_factory=dict)
    errors: dict = field(default_factory=dict)
    facilities: list[dict] = field(default_factory=list)


def add_source_arguments(parser: argparse.ArgumentParser) -> None:
    nx, ny = grid_from_env()
    parser.add_argument("--region", required=True, help="검색 지역명")
    parser.add_argument("--station", default=os.getenv("AIRKOREA_STATION", ""), help="에어코리아 측정소명")
    parser.add_argument("--nx", type=int, default=nx)
    parser.add_argument("--ny", type=int, default=ny)
    parser.add_argument("--limit", type=int, default=50)


def collect_sources(args: argparse.Namespace) -> Collected:
    """한 곳이 실패해도 나머지는 계속 모으고, 실패한 이유는 errors에 남긴다."""
    sources = {
        "facilities": lambda: fetch_facilities(args.region, args.limit),
        "weather": lambda: fetch_weather(args.nx, args.ny),
        "air": lambda: fetch_air(args.station or args.region),
    }
    result = Collected()
    for name, fetch in sources.items():
        try:
            result.raw[name] = fetch()
        except Exception as exc:
            result.errors[name] = str(exc)
            result.raw[name] = {"error": str(exc)}
    if "facilities" not in result.errors:
        result.facilities = normalize_facilities(result.raw["facilities"])
    return result


def write_json(path: Path, value: object) -> None:
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2), encoding="utf-8")


def write_results(folder: Path, payload: dict, normalized: list[dict], columns: list[str]) -> None:
    """원본 응답(raw/), 전체 결과(latest.json), 정리한 시설 목록(json, csv)을 저장한다."""
    raw = folder / "raw"
    raw.mkdir(parents=True, exist_ok=True)
    for name, value in payload["raw"].items():
        write_json(raw / f"{name}.json", value)
    write_json(folder / "latest.json", payload)
    write_json(folder / "facilities_normalized.json", normalized)
    with (folder / "facilities.csv").open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=columns)
        writer.writeheader()
        writer.writerows({column: row.get(column, "") for column in columns} for row in payload["facilities"])
