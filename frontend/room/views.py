"""운동 기록, 방 저장, 우심이 선택 API."""
from django.http import JsonResponse
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_GET, require_http_methods, require_POST

from ..accounts.access import GUEST_VIEW_ONLY, app_access_required, guest_blocked, member_required
from ..common.responses import json_error, read_json, read_json_or_empty
from ..friends.friendships import are_friends
from ..models import Member, WorkoutProgress
from . import workouts
from .dragon import DESIGN_LEVEL, DRAGON_DESIGNS, character_payload, dragon_level
from .progression import level_for_calories
from .state import lock_by_level, requested_room


@never_cache
@app_access_required
@require_GET
def account_state(request):
    return JsonResponse(workouts.progress_payload(request.usim_member))


@never_cache
@app_access_required
@require_POST
@guest_blocked()
def add_workout_calories(request):
    try:
        amount = int(read_json(request).get("calories", 0))
    except (TypeError, ValueError):
        amount = 0
    if amount <= 0:
        return json_error("칼로리는 1 이상이어야 합니다.", 400)
    workouts.add_calories(request.usim_member, amount)
    return JsonResponse(workouts.progress_payload(request.usim_member))


@never_cache
@member_required
@require_POST
@guest_blocked("게스트 모드에서는 초기화할 수 없습니다.")
def reset_workout_progress(request):
    """회원이 확인 후 운동량과 레벨을 LV.1 상태로 초기화한다."""
    workouts.reset(request.usim_member)
    return JsonResponse(workouts.progress_payload(request.usim_member))


@never_cache
@member_required
@require_POST
@guest_blocked("게스트 모드에서는 기록을 되돌릴 수 없습니다.")
def undo_last_workout_calories(request):
    """가장 최근에 기록한 운동량 한 건을 되돌린다."""
    try:
        workouts.undo_last(request.usim_member)
    except workouts.NothingToUndo as reason:
        return json_error(str(reason), 400)
    return JsonResponse(workouts.progress_payload(request.usim_member))


@never_cache
@member_required
@require_http_methods(["GET", "POST"])
def room_state_api(request, member_id=None):
    """내 방은 저장하고, 친구 방은 읽기 전용으로 조회한다."""
    current = request.usim_member
    owner = current if member_id is None else Member.objects.filter(pk=member_id).first()
    if owner is None:
        return json_error("방을 찾지 못했어요.", 404)
    if owner.pk != current.pk and not are_friends(current, owner):
        return json_error("친구의 운동방만 볼 수 있어요.", 403)
    if request.method == "GET":
        return JsonResponse({"state": owner.room_state or {}, "layout": owner.room_layout or {}})
    if request.usim_guest:
        return json_error(GUEST_VIEW_ONLY, 403)
    if owner.pk != current.pk:
        return json_error("친구의 운동방은 수정할 수 없어요.", 403)

    state, layout = requested_room(read_json_or_empty(request))
    progress = WorkoutProgress.objects.filter(member=owner).first()
    lock_by_level(state, level_for_calories(progress.total_calories) if progress else 1)
    owner.room_state, owner.room_layout = state, layout
    owner.save(update_fields=["room_state", "room_layout", "updated_at"])
    return JsonResponse({"saved": True, "state": state, "layout": layout})


@never_cache
@member_required
@require_http_methods(["GET", "POST"])
def dragon_character_api(request):
    """챗봇과 프로필이 함께 사용하는 우심이 성장/선택 상태 API."""
    member = request.usim_member
    if request.method == "GET":
        return JsonResponse(character_payload(member))
    if request.usim_guest:
        return json_error("게스트 모드에서는 우심이를 변경할 수 없습니다.", 403)

    design = read_json_or_empty(request).get("design")
    level = dragon_level(member)
    if design not in DRAGON_DESIGNS:
        return json_error("선택할 수 없는 우심이입니다.", 400)
    if level < DESIGN_LEVEL:
        return json_error(f"레벨 {DESIGN_LEVEL}부터 우심이 디자인을 선택할 수 있습니다.", 403)
    member.selected_dragon_design = design
    member.save(update_fields=["selected_dragon_design", "updated_at"])
    return JsonResponse({"saved": True, **character_payload(member)})
