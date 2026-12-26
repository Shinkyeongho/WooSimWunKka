"""시설의 공개 웹페이지에서 휴무·운영 문구만 찾는다. 사이트가 자동 읽기를 막으면 읽지 않는다."""
from __future__ import annotations

import re
import urllib.error
import urllib.parse
import urllib.request
import urllib.robotparser
from dataclasses import dataclass

import requests
from bs4 import BeautifulSoup

from .http import HEADERS, TIMEOUT

MAX_HITS = 20


@dataclass(frozen=True)
class PageReader:
    """페이지를 읽는 쪽이 밝히는 이름, 기다리는 시간, 찾을 낱말."""
    user_agent: str
    timeout: int
    words: tuple[str, ...]


OPERATION_WORDS = ("휴관", "휴무", "운영시간", "운영 시간", "공사", "점검", "임시", "이용제한", "이용 제한", "폐관", "예약")
COLLECTOR = PageReader(HEADERS["User-Agent"], TIMEOUT, OPERATION_WORDS)
# 카카오맵 장소 페이지는 이용정책에서 자동 수집을 금지한다: https://devtalk.kakao.com/t/api/151772
CLOSED_SITES = ("map.kakao.com",)


def may_read(url: str, reader: PageReader) -> bool:
    """자동 수집을 금지한 사이트가 아니고 robots.txt도 허용하는지. robots.txt에 연결하지 못하면 오류를 그대로 낸다."""
    parsed = urllib.parse.urlparse(url)
    if f".{parsed.hostname}".endswith(tuple(f".{site}" for site in CLOSED_SITES)):
        return False
    robots = urllib.robotparser.RobotFileParser()
    try:
        # RobotFileParser.read()는 기다리는 시간을 정할 수 없어 직접 읽는다. 오류 번호를 보는 기준은 read()와 같다.
        with urllib.request.urlopen(f"{parsed.scheme}://{parsed.netloc}/robots.txt", timeout=reader.timeout) as response:
            robots.parse(response.read().decode("utf-8", "surrogateescape").splitlines())
    except urllib.error.HTTPError as error:
        return 400 <= error.code < 500 and error.code not in (401, 403)
    return robots.can_fetch(reader.user_agent, url)


def read_notices(url: str, reader: PageReader) -> dict:
    """페이지 글에서 찾는 낱말이 든 문장을 뽑는다. 요청이 실패하면 requests 오류를 그대로 낸다."""
    response = requests.get(url, headers={"User-Agent": reader.user_agent}, timeout=reader.timeout)
    response.raise_for_status()
    text = BeautifulSoup(response.text, "html.parser").get_text(" ", strip=True)
    hits = re.findall(r"[^.!?\n]{0,80}(?:" + "|".join(reader.words) + r")[^.!?\n]{0,120}", text, flags=re.I)
    return {"status": "ok", "url": response.url, "http_status": response.status_code, "evidence": hits[:MAX_HITS]}


def web_evidence(url: str, reader: PageReader = COLLECTOR) -> dict:
    if not url:
        return {"status": "no_homepage"}
    if not urllib.parse.urlparse(url).scheme:
        url = "https://" + url
    try:
        if not may_read(url, reader):
            return {"status": "blocked_by_robots", "url": url}
    except Exception:
        return {"status": "robots_unavailable", "url": url}
    try:
        return read_notices(url, reader)
    except requests.RequestException as exc:
        return {"status": "request_failed", "url": url, "error": str(exc)}
