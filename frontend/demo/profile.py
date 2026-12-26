"""세션에 저장한 간편 프로필."""
from .forms import ProfileStartForm

PROFILE_SESSION_KEY = "usimunkka_profile"


def get_saved_profile(request):
    """세션 프로필을 다시 검사해 유효한 세 필드만 돌려줍니다."""
    raw = request.session.get(PROFILE_SESSION_KEY)
    if not isinstance(raw, dict):
        return None
    form = ProfileStartForm(raw)
    return dict(form.cleaned_data) if form.is_valid() else None
