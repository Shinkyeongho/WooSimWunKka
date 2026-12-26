"""추천할 시설의 휴무·운영 문구를 추천하는 순간에 다시 확인한다. 결과는 DB에 저장하지 않는다."""
from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor

import requests

from ..public_data.kakao import KEYWORD, kakao_documents, kakao_key
from ..public_data.web_pages import web_evidence

MAX_WORKERS = 5
CLOSED_TODAY_WORDS = ("오늘 휴무", "금일 휴무", "오늘 휴관", "임시 휴관")
CLOSED_TODAY_PENALTY = 25


def _kakao_page(row: dict) -> str:
    """시설 이름과 주소로 카카오맵 장소 페이지를 찾는다."""
    key = kakao_key()
    name = str(row.get("facility_name") or "").strip()
    address = str(row.get("address") or "").strip()
    if not key or not name:
        return ""
    try:
        documents = kakao_documents(KEYWORD, {"query": f"{name} {address}".strip(), "size": 1}, key=key, timeout=3)
        return documents[0].get("place_url", "") if documents else ""
    except (ValueError, TypeError, requests.RequestException):
        return ""


def _evidence(row: dict) -> dict:
    """어떤 오류가 나도 추천은 계속되어야 하므로 실패도 상태로 돌려준다."""
    try:
        url = str(row.get("homepage") or "").strip() or _kakao_page(row)
        return web_evidence(url) if url else {"status": "no_public_page"}
    except Exception:
        return {"status": "crawl_failed"}


def _apply(row: dict, evidence: dict) -> None:
    hits = [str(hit).strip() for hit in evidence.get("evidence") or [] if str(hit).strip()]
    row["operation_checked_at"] = "live"
    row["operation_status"] = evidence.get("status", "")
    if hits:
        row["operation_notice"] = " / ".join(hits)[:300]
        row["reasons"].append("추천 시점 운영·휴무 공지 확인")
        closed_today = any(word in row["operation_notice"] for word in CLOSED_TODAY_WORDS)
        row["score"] = max(0, row["score"] - (CLOSED_TODAY_PENALTY if closed_today else 0))
    breakdown = row["score_breakdown"]
    breakdown["operation"] = row["score"] - breakdown.pop("before_operation")
    breakdown["final"] = row["score"]


def attach_live_operation(rows: list[dict], limit: int) -> None:
    """화면 위쪽에 보일 후보만 동시에 확인한다."""
    targets = rows[:limit]
    if not targets:
        return
    with ThreadPoolExecutor(max_workers=MAX_WORKERS) as executor:
        for row, evidence in zip(targets, executor.map(_evidence, targets)):
            _apply(row, evidence)
