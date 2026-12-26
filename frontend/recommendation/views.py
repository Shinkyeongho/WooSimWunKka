"""추천 조회 API와 추천 시설 선택 API."""
import json

from django.http import JsonResponse
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_GET, require_POST

from ..accounts.access import member_required
from ..common.coordinates import origin_or_error
from ..common.responses import json_error, read_json
from .selection import save_selection
from .service import DEFAULT_AVAILABLE_MINUTES, DEFAULT_MAX_TRAVEL_MINUTES, make_recommendations

FALLBACK_NOTICE = "DB 일치 시설이 없어 카카오 장소 검색 결과로 보완했습니다. "
LIVE_NOTICE = (
    "추천 시점에 확인 가능한 공개 운영·휴무 정보를 다시 확인했습니다. "
    "공개 페이지가 없는 시설은 확인 필요입니다."
)


def _recommend(query, region):
    sports = {value.strip().lower() for value in query.get("sports", "").split(",") if value.strip()}
    available = max(1, int(query.get("available_minutes", DEFAULT_AVAILABLE_MINUTES)))
    max_travel = max(0, int(query.get("max_travel_minutes", DEFAULT_MAX_TRAVEL_MINUTES)))
    return make_recommendations(region, sports, available, max_travel, origin_or_error(query))


@never_cache
@require_GET
def live_recommendations(request):
    province = " ".join((request.GET.get("province") or "").split())
    district = " ".join((request.GET.get("district") or "").split())
    if not province or not district:
        return json_error("시도와 시군구를 입력해주세요.", 400)
    try:
        payload = _recommend(request.GET, f"{province} {district}")
    except Exception as exc:
        return json_error("추천 데이터 조회에 실패했습니다.", 500, detail=str(exc))
    return JsonResponse({
        "source": "DATABASE_FIRST",
        "region": payload["region"],
        "environment": payload["environment"],
        "recommendations": payload["recommendations"],
        "distance_source": payload.get("distance_source", "지역 중심 좌표"),
        "notice": (FALLBACK_NOTICE if payload.get("fallback_used") else "") + LIVE_NOTICE,
    })


@never_cache
@member_required
@require_POST
def select_recommendation_api(request):
    """추천 시설을 오늘 운동 장소로 저장하고 지도 이동에 필요한 값을 반환한다."""
    try:
        payload = read_json(request)
    except json.JSONDecodeError:
        return json_error("추천 시설 정보 형식이 올바르지 않습니다.", 400)
    name = str(payload.get("name") or "").strip()
    if not name:
        return json_error("선택할 운동 시설이 없습니다.", 400)
    selected = save_selection(request.usim_member, name, payload)
    return JsonResponse({
        "selected": True,
        "id": selected.id,
        "facility_name": selected.facility_name,
        "latitude": selected.latitude,
        "longitude": selected.longitude,
    })
