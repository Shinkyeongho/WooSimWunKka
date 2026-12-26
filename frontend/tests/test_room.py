"""운동방: 레벨, 운동 기록, 저장할 때의 해금 확인."""
import json
import shutil
import subprocess
from pathlib import Path
from unittest import skipUnless

from django.test import SimpleTestCase
from django.urls import reverse

from frontend.room.progression import MAX_ROOM_LEVEL, level_start, progress_for_calories
from frontend.room.skins import SKIN_LEVELS, SPECIAL_ITEMS

from .members import MemberTestCase, make_member

LEVELS_JS = Path(__file__).resolve().parents[1] / "static" / "assets" / "js" / "room" / "levels.js"


class LevelCurveTests(SimpleTestCase):
    def test_boundaries(self):
        cases = {0: 1, 99: 1, 100: 2, 599_999: 99, 600_000: 100, 900_000: 100}
        for calories, level in cases.items():
            with self.subTest(calories):
                self.assertEqual(progress_for_calories(calories)["level"], level)

    @skipUnless(shutil.which("node"), "Node.js가 있을 때만 확인한다")
    def test_page_script_uses_the_same_curve(self):
        """화면(room/levels.js)과 서버(progression.py)가 모든 레벨 경계에서 같은 값을 내는지 본다."""
        starts = [level_start(level) for level in range(1, MAX_ROOM_LEVEL + 1)]
        totals = sorted({*starts, *(start - 1 for start in starts[1:]), 700_000})
        script = (
            f"import {{ levelInfo }} from {json.dumps(LEVELS_JS.as_uri())};"
            f"console.log(JSON.stringify({totals}.map(levelInfo)));"
        )
        done = subprocess.run(["node", "--input-type=module", "-e", script], capture_output=True, text=True, check=True)
        for total, page in zip(totals, json.loads(done.stdout), strict=True):
            server = progress_for_calories(total)
            with self.subTest(total):
                self.assertEqual(
                    (page["level"], page["exp"], page["nextExp"], page["remaining"]),
                    (server["level"], server["current_exp"], server["next_exp"], server["remaining"]),
                )


class WorkoutTests(MemberTestCase):
    def setUp(self):
        super().setUp()
        self.member = make_member("달리는감자")
        self.login(self.member)

    def total(self):
        return self.client.get(reverse("account_state")).json()["total_calories"]

    def test_record_undo_and_reset(self):
        for amount in (120, 80):
            self.post(reverse("add_workout_calories"), {"calories": amount})
        self.assertEqual(self.total(), 200)
        self.post(reverse("undo_last_workout_calories"))
        self.assertEqual(self.total(), 120)
        self.post(reverse("reset_workout_progress"))
        self.assertEqual(self.total(), 0)
        self.assertEqual(self.post(reverse("undo_last_workout_calories")).status_code, 400)

    def test_calories_must_be_positive(self):
        for calories in (0, -5, "abc", None):
            with self.subTest(calories):
                self.assertEqual(self.post(reverse("add_workout_calories"), {"calories": calories}).status_code, 400)
        self.assertEqual(self.total(), 0)


class RoomLockTests(MemberTestCase):
    def save(self, calories, skin):
        self.login(make_member(f"회원{calories}", calories))
        state = {"tone": "cream", "characterSkin": skin, "visible": {name: True for name in SPECIAL_ITEMS}}
        return self.post(reverse("room_state_api"), {"state": state, "layout": {}}).json()["state"]

    def test_locked_skin_and_items_are_not_saved(self):
        """화면을 거치지 않고 요청을 보내도 레벨이 모자라면 저장되지 않는다."""
        saved = self.save(calories=0, skin="highendMale")
        self.assertEqual(saved["characterSkin"], "default")
        self.assertFalse(any(saved["visible"].values()))

    def test_skin_opens_at_its_level(self):
        start = level_start(SKIN_LEVELS["highendMale"])
        self.assertEqual(self.save(start - 1, "highendMale")["characterSkin"], "default")
        self.assertEqual(self.save(start, "highendMale")["characterSkin"], "highendMale")

    def test_unknown_skin_becomes_default(self):
        self.assertEqual(self.save(600_000, "없는 스킨")["characterSkin"], "default")
