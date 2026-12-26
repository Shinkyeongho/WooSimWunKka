"""추천의 전체 흐름: DB 시설 찾기 → 점수 → 순서. 날씨와 외부 웹페이지만 정해진 값으로 바꾼다."""
from unittest.mock import patch

from django.db import connection
from django.test import TestCase

from frontend.recommendation.service import make_recommendations

GWANAK = (37.4784, 126.9516)
GOOD_DAY = {
    "weather": {"T1H": "20", "REH": "55", "WSD": "1.7", "RN1": "0", "PTY": "0"},
    "air": {"pm10Value": "30", "pm25Value": "12"},
}
RAINY = {**GOOD_DAY, "weather": {"T1H": "18", "REH": "92", "WSD": "3.1", "RN1": "4.5", "PTY": "1"}}
# 이름, 종류, 시도, 시군구, 관악구 중심에서 북쪽으로 떨어진 거리(위도 0.001 = 약 111m)
FACILITIES = [
    ("가까운 체육센터", "종합체육시설", "서울특별시", "관악구", 0.001),
    ("먼 체육센터", "종합체육시설", "서울특별시", "관악구", 0.006),
    ("너무 먼 체육센터", "종합체육시설", "서울특별시", "관악구", 0.050),
    ("관악 근린공원", "공원", "서울특별시", "관악구", 0.002),
    ("이웃 구 체육센터", "종합체육시설", "서울특별시", "동작구", 0.0005),
]


class RecommendationFlowTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        with connection.cursor() as cursor:
            cursor.execute("CREATE EXTENSION IF NOT EXISTS postgis")
            cursor.execute("CREATE SCHEMA IF NOT EXISTS m3_processed")
            cursor.execute(
                "CREATE TABLE m3_processed.facility (faci_nm text, ftype_nm text, fcob_nm text, cp_nm text, cpb_nm text,"
                " faci_road_addr text, faci_addr text, faci_lat double precision, faci_lot double precision)"
            )
            cursor.executemany(
                "INSERT INTO m3_processed.facility VALUES (%s, %s, '', %s, %s, '시험로 1', '', %s, %s)",
                [(name, kind, sido, gu, GWANAK[0] + north, GWANAK[1]) for name, kind, sido, gu, north in FACILITIES],
            )

    def recommend(self, sports=(), environment=GOOD_DAY, **options):
        with (
            patch("frontend.recommendation.service.environment_for_region", return_value=environment),
            patch("frontend.recommendation.service.region_coordinate", return_value=GWANAK),
            patch("frontend.recommendation.service.region_for_coordinate", return_value=("서울특별시", "관악구")),
        ):
            return make_recommendations("서울특별시 관악구", set(sports), **options)

    def names(self, **options):
        return [row["name"] for row in self.recommend(**options)["recommendations"]]

    def test_best_score_first_within_the_travel_limit(self):
        self.assertEqual(self.names(sports=["fitness"]), ["가까운 체육센터", "먼 체육센터"])

    def test_rain_moves_the_park_behind(self):
        self.assertEqual(self.names()[0], "관악 근린공원")
        self.assertEqual(self.names(environment=RAINY)[-1], "관악 근린공원")

    def test_gps_search_ignores_district_borders(self):
        self.assertEqual(self.names(sports=["fitness"], origin=GWANAK)[0], "이웃 구 체육센터")

    def test_row_explains_its_score(self):
        row = self.recommend(sports=["fitness"])["recommendations"][0]
        parts = row["score_breakdown"]
        total = parts["base"] + parts["distance"] + parts["weather"] + parts["air_quality"] + parts["operation"]
        self.assertEqual(round(total), row["score"])
        self.assertIn("관악구 시설 DB 일치", row["reasons"])
        self.assertEqual(row["travel_time"], 2)

    def test_homepage_of_a_db_facility_is_checked(self):
        """시설을 찾은 단계에서 알게 된 홈페이지가 운영 확인 단계까지 전달된다."""
        facility = {
            "facility_name": "홈페이지가 있는 체육관", "facility_type": "체육관", "address": "", "city": "서울특별시",
            "district": "관악구", "latitude": GWANAK[0], "longitude": GWANAK[1], "homepage": "https://gym.example.kr",
            "source": "DB", "operation_notice": "",
        }
        evidence = {"status": "ok", "evidence": ["오늘 휴관입니다"]}
        with (
            patch("frontend.recommendation.service.facilities_for_region", return_value=[facility]),
            patch("frontend.recommendation.operation.web_evidence", return_value=evidence) as check,
        ):
            row = self.recommend()["recommendations"][0]
        self.assertEqual(check.call_args.args[0], "https://gym.example.kr")
        self.assertEqual(row["operation_notice"], "오늘 휴관입니다")
        self.assertLess(row["score_breakdown"]["operation"], 0)

    def test_kakao_fallback_only_when_no_facility_matches(self):
        place = {
            "facility_name": "카카오 수영장", "facility_type": "수영장", "address": "", "city": "서울", "district": "관악구",
            "latitude": 37.48, "longitude": 126.95, "homepage": "", "source": "Kakao Local fallback",
            "fallback_sport": "swimming", "db_distance_km": 0.5,
        }
        with patch("frontend.recommendation.service.search_places", return_value=[place]) as search:
            self.assertFalse(self.recommend(sports=["fitness"])["fallback_used"])
            search.assert_not_called()
            found = self.recommend(sports=["swimming"])
        self.assertTrue(found["fallback_used"])
        self.assertEqual([row["name"] for row in found["recommendations"]], ["카카오 수영장"])
