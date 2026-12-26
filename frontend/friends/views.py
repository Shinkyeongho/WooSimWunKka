"""친구 조회, 친구 요청, 한마디 API."""
from django.http import JsonResponse
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_GET, require_POST

from ..accounts.access import guest_blocked, member_required
from ..common.responses import json_error, read_json_or_empty
from ..models import FriendNote, FriendRequest, Member
from .friendships import (
    accept,
    are_friends,
    decline,
    friend_ids,
    friends_of,
    has_pending_request,
    pending_requests_to,
)
from .payloads import friend_payload, note_payload, request_payload

FRIEND_CODE_PREFIX = "USIM-"
MAX_NOTE_LENGTH = 60
VISIBLE_NOTES = 5


def _friend_list(member):
    return [friend_payload(friend) for friend in friends_of(member)]


@never_cache
@member_required
@require_GET
def friends_api(request):
    return JsonResponse({"friends": _friend_list(request.usim_member)})


@never_cache
@member_required
@require_GET
def friend_lookup_api(request):
    identifier = request.GET.get("code", "").strip()
    if not identifier:
        return json_error("친구 코드 또는 아이디를 입력해주세요.", 400)
    if identifier.upper().startswith(FRIEND_CODE_PREFIX):
        target = Member.objects.filter(friend_code=identifier.upper()).first()
    else:
        target = Member.objects.filter(nickname=identifier).first()
    if target is None:
        return json_error("해당 친구 코드 또는 아이디를 찾지 못했어요.", 404)
    if target.pk == request.usim_member.pk:
        return json_error("내 친구 코드는 조회할 수 없어요.", 400)
    return JsonResponse({"friend": friend_payload(target)})


@never_cache
@member_required
@require_GET
def friend_requests_api(request):
    return JsonResponse({"requests": [request_payload(row) for row in pending_requests_to(request.usim_member)]})


@never_cache
@member_required
@require_POST
@guest_blocked()
def respond_friend_request_api(request):
    body = read_json_or_empty(request)
    try:
        request_id = int(body.get("request_id"))
    except (TypeError, ValueError):
        request_id = 0
    action = str(body.get("action", "")).strip().lower()
    if action not in {"accept", "decline"} or not request_id:
        return json_error("친구 요청 처리 정보가 올바르지 않아요.", 400)

    friend_request = pending_requests_to(request.usim_member, pk=request_id).first()
    if friend_request is None:
        return json_error("처리할 친구 요청을 찾지 못했어요.", 404)
    if action == "decline":
        decline(friend_request)
        return JsonResponse({"status": "declined"})
    accept(friend_request, request.usim_member)
    return JsonResponse({"status": "accepted", "friend": friend_payload(friend_request.requester)})


def _request_refusal(member, target):
    """친구 요청을 보낼 수 없는 이유의 응답. 보낼 수 있으면 None."""
    if target is None:
        return json_error("해당 친구 코드를 찾지 못했어요.", 404)
    if target.pk == member.pk:
        return json_error("내 친구 코드는 추가할 수 없어요.", 400)
    if are_friends(member, target):
        return json_error("이미 친구로 추가된 회원이에요.", 409, friends=_friend_list(member))
    if has_pending_request(member, target):
        return json_error("이미 친구 요청을 보냈어요.", 409)
    if has_pending_request(target, member):
        return json_error("상대가 보낸 친구 요청을 먼저 승인해주세요.", 409)
    return None


@never_cache
@member_required
@require_POST
@guest_blocked()
def add_friend_api(request):
    code = str(read_json_or_empty(request).get("friend_code", "")).strip().upper()
    if not code:
        return json_error("친구 코드를 입력해주세요.", 400)
    member, target = request.usim_member, Member.objects.filter(friend_code=code).first()
    refusal = _request_refusal(member, target)
    if refusal is not None:
        return refusal
    friend_request = FriendRequest.objects.create(requester=member, recipient=target)
    return JsonResponse({"request": request_payload(friend_request), "status": "pending"}, status=201)


@never_cache
@member_required
@require_GET
def friend_notes_api(request):
    member = request.usim_member
    authors = [member.pk, *friend_ids(member)]
    notes = FriendNote.objects.filter(author_id__in=authors).select_related("author")[:VISIBLE_NOTES]
    return JsonResponse({"notes": [note_payload(note) for note in notes]})


@never_cache
@member_required
@require_POST
@guest_blocked()
def create_friend_note_api(request):
    text = str(read_json_or_empty(request).get("text", "")).strip()
    if not text:
        return json_error("한마디를 입력해주세요.", 400)
    if len(text) > MAX_NOTE_LENGTH:
        return json_error(f"한마디는 {MAX_NOTE_LENGTH}자 이내로 입력해주세요.", 400)
    note = FriendNote.objects.create(author=request.usim_member, text=text)
    return JsonResponse({"note": note_payload(note)}, status=201)
