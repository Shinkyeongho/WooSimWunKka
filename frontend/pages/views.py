"""로그인한 뒤에 보는 화면들."""
from django.http import JsonResponse
from django.shortcuts import redirect, render
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_GET

from ..accounts.access import app_access_required, member_required
from ..friends.friendships import are_friends
from ..models import Member
from ..room.skins import CHARACTER_SKINS
from ..room.workouts import saved_calories
from . import home_recommendations
from .context import app_context


@never_cache
@member_required
def login_loading(request):
    return render(request, "pages/login_loading.html")


@never_cache
@member_required
@require_GET
def prepare_login_home(request):
    """로그인 전환 화면에서 메인 추천을 미리 계산해 다음 화면의 대기시간을 줄인다."""
    try:
        home_recommendations.preload(request)
        return JsonResponse({"ready": True})
    except Exception as exc:
        return JsonResponse({"ready": False, "error": str(exc)}, status=503)


def _room_context(request, active_tab, owner, *, is_visitor):
    return {
        **app_context(request, active_tab),
        "room_owner": owner,
        "room_is_visitor": is_visitor,
        "visitor_total_calories": saved_calories(owner),
        "character_skins": CHARACTER_SKINS,
    }


@never_cache
@app_access_required
def main_page(request):
    """회원은 자신의 방, 게스트는 오프닝에서 시작한 체험 방에 접근한다."""
    context = _room_context(request, "home", request.usim_member, is_visitor=False)
    context.update(home_recommendations.my_room_recommendations(request))
    return render(request, "frontend/home.html", context)


@never_cache
@member_required
def friend_visitor_page(request, member_id):
    """친구가 꾸민 MY ROOM을 그대로 보여주는 방문자 홈페이지."""
    owner = Member.objects.filter(pk=member_id).first()
    if owner is None or not are_friends(request.usim_member, owner):
        return redirect("friends")
    context = _room_context(request, "friends", owner, is_visitor=True)
    context.update(home_recommendations.friend_room_recommendations(request, owner.address))
    return render(request, "frontend/home.html", context)


def _tab_page(name):
    """메뉴 이름과 화면 파일 이름이 같은 단순 화면."""
    @never_cache
    @app_access_required
    def page(request):
        return render(request, f"frontend/{name}.html", app_context(request, name))
    return page


recommend_page = _tab_page("recommend")
friends_page = _tab_page("friends")
profile_page = _tab_page("profile")
diary_page = _tab_page("diary")
