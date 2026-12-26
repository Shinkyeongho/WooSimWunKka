"""외부 사이트에 보내는 요청: 읽어도 되는 페이지만 읽는지 확인한다."""
import io
from unittest.mock import patch
from urllib.error import HTTPError

from django.test import SimpleTestCase

from frontend.public_data.web_pages import COLLECTOR, may_read, web_evidence

HOMEPAGE = "https://gym.example.kr/notice"
WEB_PAGES = "frontend.public_data.web_pages"


class ReadPermissionTests(SimpleTestCase):
    def test_kakao_map_pages_are_never_requested(self):
        """카카오맵은 이용정책에서 자동 수집을 금지한다. robots.txt도 묻지 않는다."""
        with patch(f"{WEB_PAGES}.urllib.request.urlopen") as robots, patch(f"{WEB_PAGES}.requests.get") as page:
            for url in ("http://place.map.kakao.com/12345", "https://map.kakao.com/link/map/1"):
                with self.subTest(url):
                    self.assertEqual(web_evidence(url)["status"], "blocked_by_robots")
            robots.assert_not_called()
            page.assert_not_called()

    def test_robots_rules(self):
        cases = [
            ("허용", io.BytesIO(b"User-agent: *\nAllow: /"), True),
            ("금지", io.BytesIO(b"User-agent: *\nDisallow: /notice"), False),
            ("robots.txt가 없음", HTTPError(HOMEPAGE, 404, "", {}, None), True),
            ("접근 거절", HTTPError(HOMEPAGE, 403, "", {}, None), False),
            ("서버 오류", HTTPError(HOMEPAGE, 503, "", {}, None), False),
        ]
        for name, answer, allowed in cases:
            with self.subTest(name), patch(f"{WEB_PAGES}.urllib.request.urlopen", side_effect=[answer]) as robots:
                self.assertIs(may_read(HOMEPAGE, COLLECTOR), allowed)
                self.assertEqual(robots.call_args.kwargs["timeout"], COLLECTOR.timeout)
