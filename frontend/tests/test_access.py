"""누가 무엇을 할 수 있는지: 로그인하지 않은 사람, 게스트, 회원, 친구."""
from django.urls import reverse

from .members import MemberTestCase, make_friends, make_member

PAGES = ("home", "recommend", "friends", "profile", "diary")
WRITES = (
    "add_workout_calories", "reset_workout_progress", "undo_last_workout_calories", "room_state_api",
    "dragon_character_api", "add_friend_api", "respond_friend_request_api", "create_friend_note_api",
)


class AccessTests(MemberTestCase):
    def test_visitors_are_sent_to_login(self):
        for name in PAGES:
            with self.subTest(name):
                self.assertRedirects(self.client.get(reverse(name)), reverse("login"), fetch_redirect_response=False)
        for name in WRITES:
            with self.subTest(name):
                self.assertRedirects(self.post(reverse(name)), reverse("login"), fetch_redirect_response=False)

    def test_guest_can_look_but_not_write(self):
        self.enter_as_guest()
        for name in PAGES:
            with self.subTest(name):
                self.assertEqual(self.client.get(reverse(name)).status_code, 200)
        for name in WRITES:
            with self.subTest(name):
                self.assertEqual(self.post(reverse(name)).status_code, 403)

    def test_only_friends_can_visit_a_room(self):
        me, friend, stranger = make_member("나"), make_member("친구"), make_member("남")
        make_friends(me, friend)
        self.login(me)
        self.assertEqual(self.client.get(reverse("friend_visitor", args=[friend.pk])).status_code, 200)
        self.assertEqual(self.client.get(reverse("friend_room_state_api", args=[friend.pk])).status_code, 200)
        self.assertEqual(self.client.get(reverse("friend_room_state_api", args=[stranger.pk])).status_code, 403)

    def test_friend_room_is_read_only(self):
        me, friend = make_member("나"), make_member("친구")
        make_friends(me, friend)
        self.login(me)
        response = self.post(reverse("friend_room_state_api", args=[friend.pk]), {"state": {"tone": "blue"}})
        self.assertEqual(response.status_code, 403)
        friend.refresh_from_db()
        self.assertEqual(friend.room_state, {})
