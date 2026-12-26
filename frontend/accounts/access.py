"""누가 들어왔는지 확인하는 곳. 회원·게스트 판단과 접근 제한을 여기에만 둔다."""
from __future__ import annotations

from collections.abc import Callable
from functools import wraps

from django.http import HttpRequest
from django.shortcuts import redirect

from ..common.responses import json_error
from ..models import Member

GUEST_SESSION_KEY = "guest_mode"
GUEST_MEMBER_NICKNAME = "우심운까"
GUEST_VIEW_ONLY = "게스트 모드에서는 보기만 가능합니다."


def current_member(request: HttpRequest) -> Member | None:
    member_id = request.session.get("member_id")
    if not member_id:
        return None
    member = Member.objects.filter(pk=member_id).first()
    if member is None:
        request.session.pop("member_id", None)
        request.session.pop("member_nickname", None)
    return member


def is_guest(request: HttpRequest) -> bool:
    return bool(request.session.get(GUEST_SESSION_KEY))


def guest_member() -> Member | None:
    """게스트가 함께 보는 읽기 전용 체험 계정."""
    return Member.objects.filter(nickname=GUEST_MEMBER_NICKNAME).first()


def remember_member(request: HttpRequest, member: Member) -> None:
    request.session["member_id"] = member.pk
    request.session["member_nickname"] = member.nickname


def _member_or_demo(request: HttpRequest, guest: bool) -> Member | None:
    member = current_member(request)
    if member is None and guest:
        member = guest_member()
        if member is not None:
            remember_member(request, member)
    return member


def _member_access(*, without_demo_member: str) -> Callable:
    """회원과 게스트만 들여보낸다. 들어온 사람은 request.usim_member, request.usim_guest로 알 수 있다.

    without_demo_member: 게스트인데 체험 계정이 없을 때 보낼 화면.
    """
    def decorator(view: Callable) -> Callable:
        @wraps(view)
        def wrapped(request: HttpRequest, *args, **kwargs):
            guest = is_guest(request)
            member = _member_or_demo(request, guest)
            if member is None:
                return redirect(without_demo_member if guest else "login")
            request.usim_member = member
            request.usim_guest = guest
            return view(request, *args, **kwargs)
        return wrapped
    return decorator


member_required = _member_access(without_demo_member="login")
app_access_required = _member_access(without_demo_member="welcome")


def guest_blocked(message: str = GUEST_VIEW_ONLY) -> Callable:
    """게스트의 요청을 거절한다. member_required 안쪽에 붙인다."""
    def decorator(view: Callable) -> Callable:
        @wraps(view)
        def wrapped(request: HttpRequest, *args, **kwargs):
            if request.usim_guest:
                return json_error(message, 403)
            return view(request, *args, **kwargs)
        return wrapped
    return decorator
