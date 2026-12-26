"""'서울특별시 관악구' 같은 지역 이름 다루기."""
from __future__ import annotations

SIDO_SUFFIXES = ("특별자치도", "특별시", "광역시", "자치시")


def split_region(region: str) -> tuple[str, str]:
    """(시도, 시군구). 한 단어뿐이면 둘 다 빈 글자."""
    parts = (region or "").split()
    return (parts[0], parts[-1]) if len(parts) >= 2 else ("", "")


def short_sido(sido: str) -> str:
    """에어코리아가 쓰는 짧은 시도 이름. 예: 서울특별시 → 서울"""
    for suffix in SIDO_SUFFIXES:
        sido = sido.replace(suffix, "")
    return sido.strip()
