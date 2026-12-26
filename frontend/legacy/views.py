"""예전 주소. 지금 화면에서는 부르지 않지만 주소가 살아 있어 동작을 그대로 둔다."""
from django.http import JsonResponse
from django.shortcuts import redirect, render
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_POST

from ..demo.profile import PROFILE_SESSION_KEY, get_saved_profile
from ..models import Profile


@never_cache
def recommend_home(request):
    """
    내 지역 추천 전용 화면.

    데이터 원천은 로그인 세션의 profile.city 하나만 사용한다.
    다른 지역 선택값(target_region)은 이 view에서 읽지 않는다.
    """
    profile = get_saved_profile(request)

    if profile is None:
        return redirect("login")

    selected_region = str(profile.get("city", "")).strip()

    if not selected_region:
        return redirect("login")

    return render(
        request,
        "frontend/recommend_home.html",
        {
            "profile": profile,
            "selected_region": selected_region,
            "recommend_mode": "home",
        },
    )


@never_cache
def recommend_custom(request):
    """
    다른 지역 추천 전용 화면.

    데이터 원천은 이 요청의 target_region query parameter만 사용한다.
    profile.city는 사용자 표시용으로만 남고 추천 지역을 덮어쓰지 않는다.
    """
    profile = get_saved_profile(request)

    if profile is None:
        return redirect("login")

    selected_region = request.GET.get("target_region", "").strip()

    if not selected_region:
        return redirect("index")

    return render(
        request,
        "frontend/recommend_custom.html",
        {
            "profile": profile,
            "selected_region": selected_region,
            "recommend_mode": "custom",
        },
    )


@never_cache
@require_POST
def clear_profile(request):
    """저장된 프로필 삭제 후 로그인으로 이동."""
    profile_id = request.session.get("profile_id")
    if profile_id:
        Profile.objects.filter(pk=profile_id).delete()
    request.session.pop("profile_id", None)
    request.session.pop(PROFILE_SESSION_KEY, None)
    return redirect("login")


@never_cache
def check_nickname(request):
    nickname = request.GET.get("nickname", "").strip()
    current_id = request.session.get("profile_id")
    query = Profile.objects.filter(nickname=nickname)
    if current_id:
        query = query.exclude(pk=current_id)
    return JsonResponse({"available": bool(nickname) and not query.exists()})


@never_cache
def local_consumption(request):
    """운동 후 지역 소비 페이지."""
    profile = get_saved_profile(request)

    return render(
        request,
        "frontend/local_consumption.html",
        {
            "profile": profile,
        },
    )
