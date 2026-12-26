"""기상청 단기예보 조회서비스."""
from __future__ import annotations

import os
from datetime import datetime

from .http import get_json, service_key

BASE = "https://apis.data.go.kr/1360000/VilageFcstInfoService_2.0"


def grid_from_env() -> tuple[int, int]:
    """기상청 격자 좌표. KMA_NX, KMA_NY가 없으면 서울(60, 127)."""
    return int(os.getenv("KMA_NX", "60")), int(os.getenv("KMA_NY", "127"))


def fetch_weather(nx: int, ny: int) -> dict:
    key = service_key("KMA_SERVICE_KEY")
    now = datetime.now().astimezone()
    base_date = now.strftime("%Y%m%d")
    # 단기예보 발표 시각은 정시 기준이다. 최근 발표 시각을 계산한다.
    base_time = f"{23 if now.hour < 2 else now.hour // 3 * 3:02d}00"
    common = {
        "serviceKey": key, "pageNo": 1, "numOfRows": 1000, "dataType": "JSON",
        "base_date": base_date, "base_time": base_time, "nx": nx, "ny": ny,
    }
    ultra = get_json(f"{BASE}/getUltraSrtNcst", {**common, "base_time": f"{now.hour:02d}00"})
    forecast = get_json(f"{BASE}/getVilageFcst", common)
    return {
        "ultra_srt_ncst": ultra,
        "vilage_fcst": forecast,
        "request": {"nx": nx, "ny": ny, "base_date": base_date, "base_time": base_time},
    }
