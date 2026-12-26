"""친구 화면에 내보내는 값. 공개해도 되는 것만 담는다."""
from __future__ import annotations

from django.utils import timezone

from ..models import FriendNote, FriendRequest, Member
from ..room.workouts import saved_calories
from .codes import ensure_friend_code

UNKNOWN_REGION = "지역 미설정"


def friend_payload(member: Member) -> dict:
    ensure_friend_code(member)
    total = saved_calories(member)
    return {
        "id": member.pk,
        "friend_code": member.friend_code,
        "nickname": member.nickname,
        "region": member.address or UNKNOWN_REGION,
        "sport": "fitness",
        "preferred_sports": ["fitness"],
        "calories": total,
        "status": "운동 기록 있음" if total else "운동 기다리는 중",
        "message": "오늘도 같이 움직여요!",
        "mood": "energy" if total else "ready",
        "pose": "main",
    }


def request_payload(friend_request: FriendRequest) -> dict:
    requester = friend_request.requester
    return {
        "id": friend_request.pk,
        "nickname": requester.nickname,
        "friend_code": requester.friend_code,
        "region": requester.address or UNKNOWN_REGION,
        "created_at": timezone.localtime(friend_request.created_at).strftime("%m/%d %H:%M"),
    }


def note_payload(note: FriendNote) -> dict:
    return {
        "id": note.pk,
        "author": note.author.nickname,
        "text": note.text,
        "time": timezone.localtime(note.created_at).strftime("%H:%M"),
    }
