"""시설 하나의 추천 점수. 기본 45점 + 거리 최대 40점에 날씨·대기질 규칙을 더하고 0~99로 맞춘다.

규칙을 더하거나 점수를 바꿀 때는 ENVIRONMENT_RULES 표만 고친다.
"""
from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field

from .environment import Conditions

BASE_SCORE = 45
FALLBACK_BASE_SCORE = 70
MINUTES_PER_KM = 20
WEATHER, AIR = "weather", "air_quality"


@dataclass(frozen=True)
class Rule:
    """조건이 맞으면 점수를 더하고 이유를 남긴다. group은 점수 내역에서 보여줄 칸이다."""
    group: str
    points: int
    reason: str
    applies: Callable[[Conditions, bool], bool]  # (환경, 실외인지)


# 값이 없는(None) 환경 정보로는 점수를 바꾸지 않는다. 이유는 표의 순서대로 보인다.
ENVIRONMENT_RULES = (
    Rule(WEATHER, -24, "강수 가능성으로 실내 시설 우선", lambda now, outdoor: now.raining and outdoor),
    Rule(WEATHER, +8, "비가 와서 실내 시설 우선", lambda now, outdoor: now.raining and not outdoor),
    Rule(WEATHER, -10, "기온이 실외 운동에 불리함",
         lambda now, outdoor: outdoor and now.temperature is not None and (now.temperature < 5 or now.temperature > 30)),
    Rule(WEATHER, +6, "기온이 실외 운동에 적합",
         lambda now, outdoor: outdoor and now.temperature is not None and 10 <= now.temperature <= 25),
    Rule(WEATHER, -8, "습도가 높아 실내 운동 우선",
         lambda now, outdoor: outdoor and now.humidity is not None and now.humidity >= 80),
    Rule(WEATHER, +4, "습도가 실외 운동에 적합",
         lambda now, outdoor: outdoor and now.humidity is not None and 40 <= now.humidity <= 70),
    Rule(WEATHER, -8, "풍속이 높아 실내 운동 우선",
         lambda now, outdoor: outdoor and now.wind_speed is not None and now.wind_speed >= 8),
    Rule(AIR, +14, "미세먼지가 높아 실내 시설 우선", lambda now, outdoor: now.bad_air and not outdoor),
    Rule(AIR, +5, "미세먼지가 양호해 실외 운동 가능", lambda now, outdoor: not now.bad_air and outdoor),
)


@dataclass(frozen=True)
class Score:
    base: int
    distance: float
    adjustments: dict[str, float] = field(default_factory=lambda: {WEATHER: 0, AIR: 0})
    reasons: tuple[str, ...] = ()
    total: float = 0.0

    @property
    def final(self) -> int:
        return max(0, min(99, round(self.total)))

    def breakdown(self) -> dict:
        """화면의 점수 내역. before_operation은 운영정보 확인 단계에서 쓰고 지운다."""
        return {
            "base": self.base,
            "distance": round(self.distance, 2),
            **self.adjustments,
            "operation": 0,
            "final": self.final,
            "before_operation": self.final,
        }


def _km(distance: float | None, max_travel: int) -> float:
    """거리를 모르면(또는 0이면) 이동 가능 시간만큼 떨어져 있다고 본다."""
    return distance or (max_travel / MINUTES_PER_KM)


def travel_minutes(distance: float | None) -> int | None:
    return None if distance is None else round(distance * MINUTES_PER_KM)


def score_facility(distance: float | None, max_travel: int, conditions: Conditions, outdoor: bool) -> Score:
    distance_score = max(0.0, 40.0 - _km(distance, max_travel) * 18.0)
    total = float(BASE_SCORE) + distance_score
    adjustments, reasons = {WEATHER: 0.0, AIR: 0.0}, []
    for rule in ENVIRONMENT_RULES:
        if rule.applies(conditions, outdoor):
            total += rule.points
            adjustments[rule.group] += rule.points
            reasons.append(rule.reason)
    return Score(BASE_SCORE, distance_score, adjustments, tuple(reasons), total)


def score_fallback(distance: float | None, max_travel: int) -> Score:
    """카카오 장소 검색 결과는 정보가 적어 거리만으로 점수를 낸다."""
    penalty = _km(distance, max_travel) * 12.0
    return Score(FALLBACK_BASE_SCORE, -penalty, total=max(25.0, 70.0 - penalty))
