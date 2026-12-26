"""운동방 캐릭터 스킨과 특별 소품의 해금 레벨.

화면의 버튼(home.html), 화면 스크립트, 서버의 저장 확인이 모두 이 표 하나를 쓴다.
"""
from __future__ import annotations

from dataclasses import dataclass

DEFAULT_SKIN = "default"
SPECIAL_ITEM_LEVEL = 20
SPECIAL_ITEMS = ("specialShelf", "specialTurntable", "specialAmp", "specialSofa", "specialRug", "specialLamp")


@dataclass(frozen=True)
class CharacterSkin:
    key: str
    unlock_level: int
    label: str
    alt: str
    image: str


def _special(name: str) -> str:
    return f"assets/images/room/special/{name}.png"


CHARACTER_SKINS = (
    CharacterSkin(DEFAULT_SKIN, 1, "기본 캐릭터", "기본 캐릭터", "assets/images/character/player_main.png"),
    CharacterSkin("rockMale", 20, "ROCK MALE", "락 캐릭터 남성", _special("rock-male")),
    CharacterSkin("rockFemale", 20, "ROCK FEMALE", "락 캐릭터 여성", _special("rock-female")),
    CharacterSkin("highendMale", 50, "HIGHEND MALE", "하이엔드 트레이닝 남성", _special("highend-male")),
    CharacterSkin("highendFemale", 50, "HIGHEND FEMALE", "하이엔드 트레이닝 여성", _special("highend-female")),
    CharacterSkin("hanbokFemale", 5, "HANBOK FEMALE", "한복 캐릭터 여성", _special("hanbok-female")),
    CharacterSkin("hanbokMale", 5, "HANBOK MALE", "한복 캐릭터 남성", _special("hanbok-male")),
    CharacterSkin("hanbokFemale2", 5, "HANBOK FEMALE 2", "한복 캐릭터 여성 2", _special("hanbok-female-2")),
    CharacterSkin("hanbokMale2", 5, "HANBOK MALE 2", "한복 캐릭터 남성 2", _special("hanbok-male-2")),
    CharacterSkin("hanbokRedFemale", 1, "꽃무늬 한복 여성", "꽃무늬 한복 여성", _special("hanbok-red-female")),
    CharacterSkin("hanbokOrangeMale", 1, "주황 한복 남성", "주황 한복 남성", _special("hanbok-orange-male")),
    CharacterSkin("hanbokBlackMale", 1, "검정 한복 남성", "검정 한복 남성", _special("hanbok-black-male")),
    CharacterSkin("hanbokBlackFemale", 1, "검정 한복 여성", "검정 한복 여성", _special("hanbok-black-female")),
    CharacterSkin("hanbokPinkFemale", 1, "분홍 한복 여성", "분홍 한복 여성", _special("hanbok-pink-female")),
)
SKIN_LEVELS = {skin.key: skin.unlock_level for skin in CHARACTER_SKINS}
