"""저장할 방 상태를 서버에서 다시 확인한다. 레벨이 모자라는 스킨과 소품은 저장되지 않는다."""
from __future__ import annotations

from .skins import DEFAULT_SKIN, SKIN_LEVELS, SPECIAL_ITEM_LEVEL, SPECIAL_ITEMS


def _dict(value: object) -> dict:
    return value if isinstance(value, dict) else {}


def requested_room(body: dict) -> tuple[dict, dict]:
    """요청 본문에서 (방 상태, 가구 위치)를 꺼낸다."""
    return _dict(body.get("state")), _dict(body.get("layout"))


def lock_by_level(state: dict, level: int) -> None:
    """이 레벨에서 쓸 수 없는 스킨은 기본 캐릭터로, 특별 소품은 숨김으로 바꾼다."""
    skin = state.get("characterSkin", DEFAULT_SKIN)
    if skin not in SKIN_LEVELS or level < SKIN_LEVELS[skin]:
        skin = DEFAULT_SKIN
    state["characterSkin"] = skin
    visible = _dict(state.get("visible"))
    if level < SPECIAL_ITEM_LEVEL:
        visible.update(dict.fromkeys(SPECIAL_ITEMS, False))
    state["visible"] = visible
