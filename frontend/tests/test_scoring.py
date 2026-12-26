"""추천 점수 규칙: 표의 규칙이 정해진 조건에서만, 정해진 점수로 적용되는지 확인한다."""
from unittest.mock import patch

from django.test import SimpleTestCase

from frontend.recommendation.environment import Conditions
from frontend.recommendation.operation import CLOSED_TODAY_PENALTY, attach_live_operation
from frontend.recommendation.scoring import score_facility, score_fallback
from frontend.recommendation.sports import canonical_sports, is_outdoor, sport_of

OUTDOOR, INDOOR = True, False


def conditions(pm10="30", pm25="12", **weather):
    """따로 정하지 않은 날씨는 점수를 바꾸지 않는 값이다."""
    calm = {"T1H": "8", "REH": "35", "WSD": "2", "RN1": "0", "PTY": "0"}
    return Conditions.read({"weather": {**calm, **weather}, "air": {"pm10Value": pm10, "pm25Value": pm25}})


def adjustment(outdoor, group="weather", **values):
    return score_facility(0.5, 20, conditions(**values), outdoor).adjustments[group]


class EnvironmentRuleTests(SimpleTestCase):
    def test_weather_points(self):
        cases = [
            # 설명, 실외인지, 날씨, 더해질 점수
            ("비 오는 실외", OUTDOOR, {"PTY": "1"}, -24),
            ("비 오는 실내", INDOOR, {"PTY": "1"}, +8),
            ("강수량만 있어도 비로 본다", OUTDOOR, {"RN1": "0.5"}, -24),
            ("5도 미만", OUTDOOR, {"T1H": "4.9"}, -10),
            ("5도는 감점 없음", OUTDOOR, {"T1H": "5"}, 0),
            ("30도는 감점 없음", OUTDOOR, {"T1H": "30"}, 0),
            ("30도 초과", OUTDOOR, {"T1H": "30.1"}, -10),
            ("10도부터 적합", OUTDOOR, {"T1H": "10"}, +6),
            ("25도까지 적합", OUTDOOR, {"T1H": "25"}, +6),
            ("습도 80 이상", OUTDOOR, {"REH": "80"}, -8),
            ("습도 40~70", OUTDOOR, {"REH": "70"}, +4),
            ("바람 8 이상", OUTDOOR, {"WSD": "8"}, -8),
            ("실내는 기온·습도·바람과 관계없음", INDOOR, {"T1H": "35", "REH": "95", "WSD": "12"}, 0),
        ]
        for name, outdoor, weather, points in cases:
            with self.subTest(name):
                self.assertEqual(adjustment(outdoor, **weather), points)

    def test_air_quality_points(self):
        cases = [
            ("좋음, 실외", OUTDOOR, "80", "35", +5),
            ("좋음, 실내", INDOOR, "80", "35", 0),
            ("PM10 81부터 나쁨, 실내", INDOOR, "81", "10", +14),
            ("PM2.5 36부터 나쁨, 실내", INDOOR, "20", "36", +14),
            ("나쁨, 실외는 가점만 없어짐", OUTDOOR, "81", "36", 0),
        ]
        for name, outdoor, pm10, pm25, points in cases:
            with self.subTest(name):
                self.assertEqual(adjustment(outdoor, "air_quality", pm10=pm10, pm25=pm25), points)

    def test_missing_weather_does_not_change_the_score(self):
        nothing = Conditions.read({"weather": {"T1H": "", "REH": None, "WSD": "abc"}, "air": {}})
        self.assertEqual(score_facility(0.5, 20, nothing, OUTDOOR).adjustments["weather"], 0)


class ScoreTests(SimpleTestCase):
    def test_nearer_facility_scores_higher(self):
        near, far = (score_facility(km, 60, conditions(), INDOOR).final for km in (0.5, 2.0))
        self.assertEqual((near, far), (76, 49))  # 45 + (40 - 거리 × 18)

    def test_unknown_distance_counts_as_the_travel_limit(self):
        self.assertEqual(
            score_facility(None, 20, conditions(), INDOOR).final,
            score_facility(1.0, 20, conditions(), INDOOR).final,
        )

    def test_score_stays_within_0_and_99(self):
        best = score_facility(0.01, 20, conditions(T1H="20", REH="50"), OUTDOOR)
        self.assertEqual(best.final, 99)
        self.assertEqual(best.breakdown()["final"], 99)

    def test_fallback_place_has_a_floor(self):
        self.assertEqual(score_fallback(1.0, 20).final, 58)
        self.assertEqual(score_fallback(10.0, 20).final, 25)


class LiveOperationTests(SimpleTestCase):
    def check(self, notices):
        row = {"facility_name": "시설", "homepage": "https://example.test", "score": 80, "reasons": [],
               "score_breakdown": {"operation": 0, "final": 80, "before_operation": 80}}
        with patch("frontend.recommendation.operation.web_evidence", return_value={"status": "ok", "evidence": notices}):
            attach_live_operation([row], limit=10)
        return row

    def test_closed_today_lowers_the_score(self):
        row = self.check(["오늘 휴무입니다"])
        self.assertEqual(row["score"], 80 - CLOSED_TODAY_PENALTY)
        self.assertEqual(row["score_breakdown"], {"operation": -CLOSED_TODAY_PENALTY, "final": 55})

    def test_other_notice_is_shown_without_a_penalty(self):
        row = self.check(["운영시간 06:00~22:00"])
        self.assertEqual((row["score"], row["operation_notice"]), (80, "운영시간 06:00~22:00"))


class SportTests(SimpleTestCase):
    def test_sport_from_name_and_type(self):
        cases = {
            ("관악산 둘레길", "산책로"): "running",
            ("신림 수영장", "수영장"): "swimming",
            ("청룡 탁구교실", "탁구장"): "badminton",
            ("도림천 자전거대여소", ""): "cycling",
            ("크로스핏 관악", "체력단련장"): "crossfit",
            ("서울 FITNESS 클럽", ""): "fitness",
            ("미성 당구장", "당구장"): "unknown",
            ("공원 수영장", "수영장"): "running",  # 표에서 앞에 있는 종목이 먼저다
        }
        for (name, kind), sport in cases.items():
            with self.subTest(name):
                self.assertEqual(sport_of({"facility_name": name, "facility_type": kind}), sport)

    def test_outdoor(self):
        self.assertTrue(is_outdoor({"facility_name": "야외 테니스장", "facility_type": ""}))
        self.assertFalse(is_outdoor({"facility_name": "관악구민체육센터", "facility_type": ""}))

    def test_korean_alias(self):
        self.assertEqual(canonical_sports({"헬스", "running"}), {"fitness", "running"})
