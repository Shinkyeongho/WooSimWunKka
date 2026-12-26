"""첫 화면, 회원가입, 로그인, 게스트 시작, 로그아웃."""
from django.contrib.auth.hashers import check_password, make_password
from django.http import JsonResponse
from django.shortcuts import redirect, render
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_GET, require_http_methods, require_POST

from ..models import Member, generate_friend_code
from .access import GUEST_SESSION_KEY, current_member, guest_member, is_guest, remember_member
from .forms import LoginForm, SignupForm

LOGIN_ERROR_MESSAGE = "아이디 또는 비밀번호 오류입니다."


def welcome(request):
    return render(request, "pages/welcome.html")


@require_POST
def guest_start(request):
    """심사위원용 우심운까 계정을 읽기 전용 게스트 세션으로 시작한다."""
    if current_member(request) is not None and not is_guest(request):
        # 이미 로그인된 사용자는 자신의 방으로 바로 보낸다.
        return redirect("home")

    demo_member = guest_member()
    if demo_member is None:
        return redirect("login")

    request.session.cycle_key()
    remember_member(request, demo_member)
    request.session[GUEST_SESSION_KEY] = True
    return redirect("home")


@never_cache
@require_http_methods(["GET", "POST"])
def signup_page(request):
    form = SignupForm(request.POST) if request.method == "POST" else SignupForm()
    if request.method == "POST" and form.is_valid():
        Member.objects.create(
            name=form.cleaned_data["name"],
            nickname=form.cleaned_data["nickname"],
            password_hash=make_password(form.cleaned_data["password"]),
            address=form.cleaned_data["address"],
            friend_code=generate_friend_code(),
        )
        return redirect("login")
    return render(request, "pages/signup.html", {"form": form})


def _find_login_member(form: LoginForm) -> Member | None:
    member = Member.objects.filter(nickname=form.cleaned_data["nickname"]).first()
    if member is not None and check_password(form.cleaned_data["password"], member.password_hash):
        return member
    return None


@never_cache
@require_http_methods(["GET", "POST"])
def login_page(request):
    if request.method == "GET":
        return render(request, "pages/login.html", {"form": LoginForm(), "error": None})

    form = LoginForm(request.POST)
    error = None
    if form.is_valid():
        member = _find_login_member(form)
        if member is not None:
            request.session.cycle_key()
            request.session.pop(GUEST_SESSION_KEY, None)
            remember_member(request, member)
            return redirect("login_loading")
        error = LOGIN_ERROR_MESSAGE
    elif request.POST.get("nickname") and request.POST.get("password"):
        # 입력 형식 오류는 필드 오류로 표시하되 계정 존재 여부는 노출하지 않는다.
        error = LOGIN_ERROR_MESSAGE
    return render(request, "pages/login.html", {"form": form, "error": error})


@require_POST
def logout_page(request):
    request.session.flush()
    return redirect("welcome")


@never_cache
@require_GET
def check_member_nickname(request):
    nickname = request.GET.get("nickname", "").strip()
    available = bool(nickname) and not Member.objects.filter(nickname=nickname).exists()
    return JsonResponse({"available": available})
