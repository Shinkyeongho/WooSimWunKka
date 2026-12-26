"""외부 사이트에 보내는 요청: 읽어도 되는 페이지만 읽는지, 한국 시각으로 묻는지 확인한다."""
import datetime as dt
import io
import os
from unittest.mock import patch
from urllib.error import HTTPError

from django.test import SimpleTestCase

from frontend.public_data import weather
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


class WeatherTimeTests(SimpleTestCase):
    def asked(self, utc):
        """서버 시계가 이 UTC 시각일 때 초단기실황에 보낸 (날짜, 시각)."""
        class Clock(dt.datetime):
            @classmethod
            def now(cls, tz=None):
                return cls.fromisoformat(f"{utc}+00:00").astimezone(tz)

        with (
            patch.object(weather, "datetime", Clock),
            patch.object(weather, "get_json", return_value={}) as get_json,
            patch.dict(os.environ, KMA_SERVICE_KEY="시험"),
        ):
            weather.fetch_weather(60, 127)
        params = next(call.args[1] for call in get_json.call_args_list if "getUltraSrtNcst" in call.args[0])
        return params["base_date"], params["base_time"]

    def test_observation_is_asked_in_korean_time(self):
        self.assertEqual(self.asked("2026-10-02T03:50"), ("20261002", "1200"))

    def test_observation_not_published_yet(self):
        """정시 관측값이 아직 올라오지 않은 시간에는 한 시간 전 값을 묻는다."""
        self.assertEqual(self.asked("2026-10-02T03:10"), ("20261002", "1100"))
        self.assertEqual(self.asked("2026-10-01T15:10"), ("20261001", "2300"))
