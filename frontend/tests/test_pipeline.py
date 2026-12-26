"""수집 파이프라인: 품질 규칙과, 통과하지 못했을 때 적재를 막는지 확인한다."""
from unittest.mock import patch

from django.test import SimpleTestCase

from frontend.public_data.collect import Collected
from pipeline.quality import FAILED, PASSED, quality_check
from pipeline.run_pipeline import check, load_if_passed

GOOD = {"facility_name": "가", "address": "나", "city": "서울특별시", "district": "관악구", "latitude": "37.4", "longitude": "126.9"}


class QualityTests(SimpleTestCase):
    def test_rules(self):
        cases = [
            ("문제 없음", [GOOD], {}, PASSED),
            ("좌표가 없어도 통과", [{**GOOD, "latitude": "", "longitude": None}], {}, PASSED),
            ("필수값 없음", [{**GOOD, "city": " "}], {"missing_required": 1}, FAILED),
            ("같은 이름과 주소", [GOOD, GOOD], {"duplicate_keys": 1}, FAILED),
            ("위도 범위 밖", [{**GOOD, "latitude": "91"}], {"invalid_coordinates": 1}, FAILED),
            ("숫자가 아닌 좌표", [{**GOOD, "longitude": "동경"}], {"invalid_coordinates": 1}, FAILED),
        ]
        for name, rows, found, status in cases:
            with self.subTest(name):
                nothing = {"missing_required": 0, "duplicate_keys": 0, "invalid_coordinates": 0}
                self.assertEqual(quality_check(rows), {**nothing, **found, "status": status})

    def test_failed_source_blocks_the_load(self):
        collected = Collected(raw={}, facilities=[GOOD], errors={"weather": "시간 초과"})
        self.assertEqual(check(collected)["status"], FAILED)

    def test_only_passed_rows_are_loaded(self):
        with patch("pipeline.run_pipeline.load_postgres", return_value=1) as load:
            self.assertEqual(load_if_passed([GOOD], FAILED, requested=True), (0, "blocked_by_quality_check"))
            self.assertEqual(load_if_passed([GOOD], PASSED, requested=False), (0, "skipped"))
            load.assert_not_called()
            self.assertEqual(load_if_passed([GOOD], PASSED, requested=True), (1, "loaded"))
