"""친구 관계 확인과 친구 요청 처리."""
from __future__ import annotations

from django.db import transaction
from django.utils import timezone

from ..models import FriendRequest, Friendship, Member


def are_friends(member: Member, other: Member) -> bool:
    return Friendship.objects.filter(member=member, friend=other).exists()


def friend_ids(member: Member) -> list[int]:
    return list(Friendship.objects.filter(member=member).values_list("friend_id", flat=True))


def friends_of(member: Member) -> list[Member]:
    return [relation.friend for relation in Friendship.objects.filter(member=member).select_related("friend")]


def has_pending_request(requester: Member, recipient: Member) -> bool:
    return FriendRequest.objects.filter(
        requester=requester, recipient=recipient, status=FriendRequest.STATUS_PENDING
    ).exists()


def pending_requests_to(member: Member, **only):
    """받은 친구 요청 중 아직 답하지 않은 것. only에 조건을 더 넣을 수 있다."""
    return FriendRequest.objects.filter(
        recipient=member, status=FriendRequest.STATUS_PENDING, **only
    ).select_related("requester")


def _close(friend_request: FriendRequest, status: str) -> None:
    friend_request.status = status
    friend_request.responded_at = timezone.now()
    friend_request.save(update_fields=["status", "responded_at"])


def decline(friend_request: FriendRequest) -> None:
    _close(friend_request, FriendRequest.STATUS_DECLINED)


def accept(friend_request: FriendRequest, recipient: Member) -> None:
    """요청을 승인하고 양쪽 방향의 친구 관계를 함께 저장한다."""
    requester = friend_request.requester
    with transaction.atomic():
        _close(friend_request, FriendRequest.STATUS_ACCEPTED)
        Friendship.objects.get_or_create(member=recipient, friend=requester)
        Friendship.objects.get_or_create(member=requester, friend=recipient)
