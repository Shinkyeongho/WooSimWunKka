"""친구: 찾기, 요청, 승인, 한마디."""
import datetime as dt

from django.urls import reverse

from frontend.models import FriendNote, FriendRequest, Friendship

from .members import MemberTestCase, make_friends, make_member


class FriendTests(MemberTestCase):
    def setUp(self):
        super().setUp()
        self.me, self.other = make_member("나"), make_member("상대")
        for member in (self.me, self.other):
            member.friend_code = f"USIM-{member.pk:06d}"
            member.save()
        self.login(self.me)

    def ask(self):
        return self.post(reverse("add_friend_api"), {"friend_code": self.other.friend_code})

    def answer(self, action):
        self.ask()
        self.login(self.other)
        request_id = self.client.get(reverse("friend_requests_api")).json()["requests"][0]["id"]
        return self.post(reverse("respond_friend_request_api"), {"request_id": request_id, "action": action})

    def test_find_by_code_or_nickname(self):
        for text in (self.other.friend_code.lower(), "상대"):
            with self.subTest(text):
                found = self.client.get(reverse("friend_lookup_api"), {"code": text}).json()
                self.assertEqual(found["friend"]["id"], self.other.pk)

    def test_accept_makes_both_sides_friends(self):
        self.assertEqual(self.answer("accept").json()["status"], "accepted")
        self.assertEqual(Friendship.objects.count(), 2)

    def test_decline_leaves_no_friendship(self):
        self.assertEqual(self.answer("decline").json()["status"], "declined")
        self.assertFalse(Friendship.objects.exists())

    def test_the_same_request_is_sent_only_once(self):
        self.assertEqual(self.ask().status_code, 201)
        self.assertEqual(self.ask().status_code, 409)
        self.assertEqual(FriendRequest.objects.count(), 1)

    def test_notes_are_shared_between_friends_only(self):
        friend = make_member("친구")
        make_friends(self.me, friend)
        for author, text in ((self.me, "내 글"), (friend, "친구 글"), (self.other, "남의 글")):
            FriendNote.objects.create(author=author, text=text)
        notes = self.client.get(reverse("friend_notes_api")).json()["notes"]
        self.assertEqual({note["text"] for note in notes}, {"내 글", "친구 글"})

    def test_note_time_is_korean_time(self):
        note = FriendNote.objects.create(author=self.me, text="아침 운동")
        FriendNote.objects.filter(pk=note.pk).update(created_at=dt.datetime(2026, 10, 1, 22, 30, tzinfo=dt.timezone.utc))
        self.assertEqual(self.client.get(reverse("friend_notes_api")).json()["notes"][0]["time"], "07:30")
