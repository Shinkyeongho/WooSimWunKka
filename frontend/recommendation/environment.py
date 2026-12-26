"""추천에 쓰는 날씨와 대기질. DB를 먼저 보고, 없으면 공공데이터 API를 부른다."""
from __future__ import annotations

from dataclasses import dataclass

from ..common.database import fetch_rows, first_existing_table
from ..public_data.air import fetch_air_nearby
from ..public_data.http import items_from_response
from ..public_data.regions import short_sido
from ..public_data.weather import fetch_weather, grid_from_env

WEATHER_TABLES = (("m3_processed", "weather_ultra_ncst"), ("processed", "weather_ultra_ncst"), ("public", "weather_ultra_ncst"))
AIR_TABLES = (("m3_processed", "air_quality"), ("processed", "air_quality"), ("public", "air_quality_processed"))
AIR_COLUMNS = '"sidoName", "stationName", "pm10Value", "pm25Value", "o3Value", "khaiValue", "dataTime", collected_at'
SIDO_NAMES = {"경기도": "경기"}
NO_RAIN = ("", "0", "강수없음")
BAD_PM10, BAD_PM25 = 81, 36


def _table(candidates: tuple[tuple[str, str], ...]) -> str:
    """있는 테이블이 하나도 없으면 마지막 후보를 쓴다(조회에서 오류가 난다)."""
    schema, name = candidates[-1]
    return first_existing_table(*candidates) or f'"{schema}"."{name}"'


def _weather() -> tuple[dict, str]:
    nx, ny = grid_from_env()
    table = _table(WEATHER_TABLES)
    rows = fetch_rows(
        f"""
        SELECT DISTINCT ON (category) category, "obsrValue", nx, ny, collected_at
        FROM {table}
        WHERE nx = %s AND ny = %s
        ORDER BY category, collected_at DESC
        """,
        (nx, ny),
    )
    weather = {row["category"]: row["obsrValue"] for row in rows}
    if weather:
        return weather, f"DB:{table}"
    try:
        items = items_from_response(fetch_weather(nx, ny).get("ultra_srt_ncst", {}))
        return {item.get("category"): item.get("obsrValue") for item in items}, "API:기상청"
    except Exception:
        return {}, ""


def _air_rows(table: str, condition: str, params: tuple) -> list[dict]:
    return fetch_rows(
        f'SELECT {AIR_COLUMNS} FROM {table} WHERE {condition} ORDER BY collected_at DESC, "dataTime" DESC LIMIT 1',
        params,
    )


def _air(sido: str, district: str) -> tuple[dict, str]:
    """시군구 이름의 측정소를 먼저 찾고, 없으면 같은 시도에서 가장 최근 값을 쓴다."""
    table = _table(AIR_TABLES)
    name = SIDO_NAMES.get(sido, short_sido(sido))
    token = district.replace("시", "").replace("군", "").replace("구", "")
    in_sido, sido_params = '"sidoName" = %s OR "sidoName" ILIKE %s', (name, f"%{name}%")
    rows = _air_rows(
        table,
        f'({in_sido}) AND ("stationName" ILIKE %s OR "stationName" ILIKE %s)',
        (*sido_params, f"%{token}%", f"%{district}%"),
    ) or _air_rows(table, in_sido, sido_params)
    if rows:
        return rows[0], f"DB:{table}"
    try:
        items = items_from_response(fetch_air_nearby(sido, district).get("measurements", {}))
    except Exception:
        return {}, ""
    return (items[0], "API:에어코리아") if items and items[0] else ({}, "")


def environment_for_region(sido: str, district: str) -> dict:
    weather, weather_source = _weather()
    air, air_source = _air(sido, district)
    return {"weather": weather, "weather_source": weather_source, "air": air, "air_source": air_source}


def _number(value: object) -> float | None:
    try:
        return None if value in (None, "", "강수없음") else float(value)
    except (TypeError, ValueError):
        return None


@dataclass(frozen=True)
class Conditions:
    """점수 규칙이 보는 환경 값. 값이 없으면 None이고, 그 규칙은 적용되지 않는다."""
    temperature: float | None
    humidity: float | None
    wind_speed: float | None
    rain_amount: float
    precipitation_type: str
    pm10: float | None
    pm25: float | None

    @classmethod
    def read(cls, environment: dict) -> Conditions:
        weather, air = environment.get("weather", {}), environment.get("air", {})
        return cls(
            temperature=_number(weather.get("T1H")),
            humidity=_number(weather.get("REH")),
            wind_speed=_number(weather.get("WSD")),
            rain_amount=_number(weather.get("RN1")) or 0,
            precipitation_type=str(weather.get("PTY") or "0"),
            pm10=_number(air.get("pm10Value")),
            pm25=_number(air.get("pm25Value")),
        )

    @property
    def raining(self) -> bool:
        return self.precipitation_type not in NO_RAIN or self.rain_amount > 0

    @property
    def bad_air(self) -> bool:
        return (self.pm10 is not None and self.pm10 >= BAD_PM10) or (self.pm25 is not None and self.pm25 >= BAD_PM25)

    def metrics(self) -> dict:
        return {
            "temperature_c": self.temperature,
            "humidity_percent": self.humidity,
            "wind_speed_mps": self.wind_speed,
            "rain_1h_mm": self.rain_amount,
            "precipitation_type": self.precipitation_type,
            "pm10": self.pm10,
            "pm25": self.pm25,
        }
