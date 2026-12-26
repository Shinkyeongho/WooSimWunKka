"""실제 브라우저로 화면을 눌러 보는 시험. Playwright가 없으면 건너뛴다.

준비: pip install -r requirements-test.txt && playwright install chromium
"""
import os
from unittest import skipUnless
from unittest.mock import patch

from django.contrib.staticfiles.testing import StaticLiveServerTestCase
from django.urls import reverse

from frontend.models import FriendNote

from .members import make_friends, make_member

try:
    from playwright.sync_api import expect, sync_playwright
except ModuleNotFoundError:
    sync_playwright = None

FACILITY = {
    "name": "시험 체육관", "sport": "fitness", "score": 80, "distance_km": 0.4, "travel_time": 8, "indoor": True,
    "reasons": ["<img src=x onerror=window.hacked=1>"],
}


@skipUnless(sync_playwright, "Playwright가 있을 때만 확인한다")
class BrowserTestCase(StaticLiveServerTestCase):
    @classmethod
    def setUpClass(cls):
        # Playwright는 이벤트 루프를 쓴다. 시험 코드가 같은 스레드에서 DB를 써도 되게 한다.
        cls.enterClassContext(patch.dict(os.environ, DJANGO_ALLOW_ASYNC_UNSAFE="true"))
        super().setUpClass()
        playwright = cls.enterClassContext(sync_playwright())
        cls.browser = playwright.chromium.launch(executable_path=os.environ.get("CHROMIUM_PATH"))
        cls.addClassCleanup(cls.browser.close)

    def setUp(self):
        # 시설·날씨 테이블이 없는 시험용 DB라서 추천은 정해진 결과로 바꾼다.
        result = {"region": "", "environment": {}, "recommendations": [FACILITY]}
        for module in ("pages.home_recommendations", "recommendation.views"):
            self.enterContext(patch(f"frontend.{module}.make_recommendations", return_value=result))
        self.me = make_member("달리는감자")

    def open(self, name, ready):
        """달리는감자로 로그인한 새 브라우저에서 화면을 열고, 마지막에 채워지는 ready가 보일 때까지 기다린다."""
        session = self.client.session
        session["member_id"] = self.me.pk
        session.save()
        context = self.browser.new_context(viewport={"width": 1440, "height": 1000})
        self.addCleanup(context.close)
        context.set_default_timeout(5000)
        context.route(lambda url: not url.startswith(self.live_server_url), lambda route: route.abort())
        context.add_cookies([{"name": "sessionid", "value": session.session_key, "url": self.live_server_url}])
        page = context.new_page()
        page.goto(self.live_server_url + reverse(name))
        page.wait_for_selector(ready)
        return page


class RoomPageTests(BrowserTestCase):
    def open_room(self):
        return self.open("home", ready="#spotlightTags span")

    def test_tags_in_a_note_are_shown_as_text(self):
        text = "<img src=x onerror=window.hacked=1>"
        friend = make_member("만렙")
        make_friends(self.me, friend)
        FriendNote.objects.create(author=friend, text=text)
        page = self.open_room()
        expect(page.locator("#homeTalkList span")).to_have_text(text)
        expect(page.locator("#spotlightTags span")).to_have_text(FACILITY["reasons"][0])
        self.assertIsNone(page.evaluate("window.hacked ?? null"))

    def test_room_guide_stays(self):
        page = self.open_room()
        expect(page.locator(".room-title-copy small")).to_contain_text("마우스로 드래그해서")

    def test_cancelled_choices_do_not_come_back(self):
        page = self.open_room()
        page.click("#openCustomizer")
        page.click("button[data-tone=sage]")
        page.click("#closeCustomizer")
        page.fill("#workoutCaloriesInput", "5")
        page.click("#workoutLogForm button[type=submit]")
        expect(page.locator("#roomTotalCalories")).to_contain_text("5 kcal")
        expect(page.locator("#sportsRoom")).to_have_attribute("data-tone", "cream")

    def test_layout_reset_survives_reload(self):
        page = self.open_room()
        lamp = page.locator("[data-room-item=finalLamp]")
        start = lamp.get_attribute("data-x")
        lamp.focus()
        for _ in range(3):
            with page.expect_response("**/api/room-state/"):
                page.keyboard.press("Shift+ArrowRight")
        self.assertNotEqual(lamp.get_attribute("data-x"), start)
        with page.expect_response("**/api/room-state/"):
            page.click("#resetRoomLayout")
        page.reload()
        page.wait_for_selector("#spotlightTags span")
        expect(lamp).to_have_attribute("data-x", start)


class FriendsPageTests(BrowserTestCase):
    def test_refusal_reason_stays(self):
        friend = make_member("만렙")
        friend.friend_code = "USIM-CCCCCC"
        friend.save()
        page = self.open("friends", ready=".friend-empty-copy")
        for message in ("친구 요청을 보냈어요", "이미"):
            page.fill("#friendCodeInput", friend.friend_code)
            page.click("#friendLookupButton")
            page.click("#friendAddButton")
            expect(page.locator("#friendAddFeedback")).to_contain_text(message)


class CoachPanelTests(BrowserTestCase):
    def panel_after(self, *widths):
        """첫 폭에서 우심이 대화창을 연 뒤 창의 폭을 한 번에 바꾸고, 대화창이 놓인 자리를 돌려준다."""
        page = self.open("friends", ready=".friend-empty-copy")
        for index, width in enumerate(widths):
            page.set_viewport_size({"width": width, "height": 1000})
            if index == 0:
                page.click("#usimChatLauncher")
            # 자리는 화면을 그릴 때 정해지므로 두 번 그릴 때까지 기다린다.
            page.evaluate("() => new Promise(done => requestAnimationFrame(() => requestAnimationFrame(done)))")
        return page.locator("#usimChatPanel").bounding_box()

    def test_panel_opened_wide_fits_after_narrowing(self):
        panel = self.panel_after(2560, 500)
        self.assertGreaterEqual(panel["x"], 0)
        self.assertEqual(panel, self.panel_after(500))

    def test_panel_opened_narrow_fills_after_widening(self):
        widened, opened_wide = self.panel_after(500, 2560), self.panel_after(2560)
        # 높이는 살짝 움직이는 우심이의 머리에 맞추므로 1px쯤 달라질 수 있어 가로만 본다.
        for side in ("x", "width"):
            self.assertEqual(widened[side], opened_wide[side])
