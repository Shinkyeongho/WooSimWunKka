"""여러 시험이 함께 쓰는 회원 만들기와 로그인."""
import json
from unittest.mock import patch

from django.test import TestCase

from frontend.accounts.access import GUEST_MEMBER_NICKNAME, GUEST_SESSION_KEY
from frontend.models import Friendship, Member, WorkoutProgress


def make_member(nickname, calories=0, address="서울특별시 관악구"):
    member = Member.objects.create(name="시험", nickname=nickname, password_hash="-", address=address)
    WorkoutProgress.objects.create(member=member, total_calories=calories)
    return member


def make_friends(one, other):
    Friendship.objects.create(member=one, friend=other)
    Friendship.objects.create(member=other, friend=one)


class MemberTestCase(TestCase):
    def setUp(self):
        # 운동방 화면은 추천도 함께 계산한다. 시설·날씨 테이블이 없는 시험용 DB에서는 빈 결과로 바꾼다.
        recommendations = patch("frontend.pages.home_recommendations.make_recommendations", return_value={"recommendations": []})
        recommendations.start()
        self.addCleanup(recommendations.stop)

    def login(self, member):
        self._session(member_id=member.pk)

    def enter_as_guest(self):
        make_member(GUEST_MEMBER_NICKNAME)
        self._session(**{GUEST_SESSION_KEY: True})

    def _session(self, **values):
        session = self.client.session
        session.update(values)
        session.save()

    def post(self, url, body=None):
        return self.client.post(url, json.dumps(body or {}), content_type="application/json")
