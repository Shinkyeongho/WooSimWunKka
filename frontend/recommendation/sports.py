"""시설 이름과 유형으로 종목과 실내외를 정한다. 낱말을 더하거나 종목을 늘릴 때는 표만 고친다."""
from __future__ import annotations

UNKNOWN_SPORT = "unknown"

# 앞에 있는 종목부터 본다. 예: '공원 수영장'은 running
SPORT_WORDS = (
    ("running", ("공원", "운동장", "야구장", "축구장", "풋살", "테니스장", "골프장", "야외", "둘레길")),
    ("swimming", ("수영",)),
    ("badminton", ("배드민턴", "탁구", "테니스")),
    ("cycling", ("자전거", "사이클")),
    ("crossfit", ("크로스핏", "기능성", "하이록스")),
    ("fitness", (
        "헬스", "체력단련", "피트니스", "휘트니스", "fitness", "스포츠센터", "스포츠 센터",
        "체육센터", "체육관", "종합체육시설", "근력", "웨이트",
    )),
    ("running", ("러닝", "육상")),
)
OUTDOOR_WORDS = ("공원", "운동장", "야구장", "축구장", "풋살", "테니스장", "골프장", "야외", "실외")

# 화면에서 종목을 부르는 다른 이름
SPORT_ALIASES = {"헬스": "fitness"}


def _text(facility: dict) -> str:
    return f"{facility.get('facility_name', '')} {facility.get('facility_type', '')}".lower()


def sport_of(facility: dict) -> str:
    text = _text(facility)
    return next((sport for sport, words in SPORT_WORDS if any(word in text for word in words)), UNKNOWN_SPORT)


def is_outdoor(facility: dict) -> bool:
    text = _text(facility)
    return any(word in text for word in OUTDOOR_WORDS)


def canonical_sports(sports: set[str]) -> set[str]:
    return {SPORT_ALIASES.get(sport, sport) for sport in sports}
