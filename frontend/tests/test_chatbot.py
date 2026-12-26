"""AI 코치: 근거 붙이기, 대화 기억, 실패했을 때의 답. OpenAI는 부르지 않고 대역으로 바꾼다."""
import json
from unittest.mock import patch

from django.urls import reverse

from .members import MemberTestCase, make_member

ASK = "frontend.chatbot.service.ask"
RECOMMEND = "frontend.chatbot.context.make_recommendations"
FOUND = {
    "region": "서울특별시 관악구", "environment": {"metrics": {}},
    "recommendations": [{"name": f"시설{number}", "score": 90 - number, "reasons": []} for number in range(5)],
}


@patch.dict("os.environ", {"OPENAI_API_KEY": "test-key"})
class ChatbotTests(MemberTestCase):
    def setUp(self):
        super().setUp()
        self.login(make_member("달리는감자"))

    def send(self, message, reply="좋아!", **options):
        with patch(ASK, return_value=reply, **options) as ask, patch(RECOMMEND, return_value=FOUND) as recommend:
            response = self.post(reverse("chatbot_message"), {"message": message, "profile": {}})
        self.prompt = ask.call_args.args[2] if ask.called else ""
        self.recommended = recommend.called
        return response

    def test_place_question_gets_the_top_three_facilities(self):
        answer = self.send("근처 체육관 추천해줘").json()
        self.assertEqual([row["name"] for row in answer["recommendations"]], ["시설0", "시설1", "시설2"])
        self.assertIn("시설0", self.prompt)

    def test_small_talk_does_not_search_facilities(self):
        self.assertEqual(self.send("안녕").json()["recommendations"], [])
        self.assertFalse(self.recommended)

    def test_previous_answer_is_remembered_until_cleared(self):
        self.send("안녕", reply="첫 번째 대답")
        self.send("그다음은?")
        self.assertIn("첫 번째 대답", self.prompt)
        self.post(reverse("chatbot_clear"))
        self.send("그다음은?")
        self.assertNotIn("첫 번째 대답", self.prompt)

    def test_failures_become_messages(self):
        cases = ((RuntimeError("키 없음"), 503, "키 없음"), (ValueError("boom"), 502, "AI 코치가 잠시 쉬고 있어요."))
        for error, status, text in cases:
            with self.subTest(status), self.assertLogs("frontend.chatbot.views"):
                response = self.send("안녕", side_effect=error)
                self.assertEqual(response.status_code, status)
                self.assertIn(text, response.json()["error"])
                self.assertNotIn("boom", json.dumps(response.json()))

    def test_message_length_limit(self):
        self.assertEqual(self.send("가" * 601).status_code, 400)
        self.assertEqual(self.send("  ").status_code, 400)
