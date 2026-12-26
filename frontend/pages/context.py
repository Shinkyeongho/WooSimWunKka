"""앱 안쪽 화면이 함께 쓰는 값: 현재 메뉴, 회원, 방문자 수."""
from django.utils import timezone

from ..models import SiteVisit


def _count_visit(request):
    """브라우저 하나를 하루에 한 번만 세고 (오늘, 전체) 방문자 수를 돌려준다."""
    if not request.session.session_key:
        request.session.create()
    today = timezone.localdate()
    SiteVisit.objects.get_or_create(visitor_key=request.session.session_key, visited_on=today)
    return (
        SiteVisit.objects.filter(visited_on=today).count(),
        SiteVisit.objects.values("visitor_key").distinct().count(),
    )


def app_context(request, active_tab):
    """member_required 또는 app_access_required를 지난 요청에서만 부른다."""
    today, total = _count_visit(request)
    return {
        "active_tab": active_tab,
        "member": request.usim_member,
        "is_guest": request.usim_guest,
        "site_today": today,
        "site_total": total,
    }
