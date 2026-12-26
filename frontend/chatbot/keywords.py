"""질문에서 무엇을 찾아볼지 정하는 낱말 표."""
from __future__ import annotations

RECOMMENDATION_KEYWORDS = (
    "추천", "오늘 뭐", "뭐 할", "뭐하지", "어디서", "어디 가", "근처", "주변", "시설", "체육관",
    "운동할까", "운동 뭐", "날씨", "미세먼지", "대기질", "러닝", "달리기", "자전거", "헬스", "크로스핏",
)
EXERCISE_COACH_KEYWORDS = (
    "컨디션", "맨몸", "루틴", "운동처방", "운동 처방", "피곤", "몸이 무거", "가볍게",
    "스트레칭", "스쿼트", "푸시업", "팔굽혀펴기", "런닝", "러닝", "자전거", "헬스",
    "오늘 운동", "운동 추천", "운동 뭐", "운동할까",
)
SAFETY_KEYWORDS = (
    "통증", "아파", "아픈", "부상", "다쳤", "어지러", "호흡곤란", "숨이 차", "숨차",
    "흉통", "가슴이 아", "무릎이 아", "허리가 아", "발목이 아", "목이 아",
)
EXERCISE_SEARCH_TERMS = {
    "맨몸": ("맨몸", "체중", "스쿼트", "런지", "팔굽혀펴기", "푸시업"),
    "스트레칭": ("스트레칭", "유연성", "가동성"),
    "러닝": ("러닝", "달리기", "걷기", "유산소"),
    "자전거": ("자전거", "사이클"),
    "헬스": ("근력", "웨이트", "저항", "근육"),
}
DEFAULT_SEARCH_TERMS = ("운동", "체력", "건강")


def mentions(message: str, keywords: tuple[str, ...]) -> bool:
    lowered = message.lower()
    return any(keyword in lowered for keyword in keywords)


def exercise_search_terms(message: str) -> tuple[str, ...]:
    """운동처방 데이터에서 찾을 낱말. 질문에 나온 운동이 없으면 넓은 낱말로 찾는다."""
    lowered = message.lower()
    terms = [term for trigger, terms in EXERCISE_SEARCH_TERMS.items() if trigger in lowered for term in terms]
    return tuple(dict.fromkeys(terms)) or DEFAULT_SEARCH_TERMS
