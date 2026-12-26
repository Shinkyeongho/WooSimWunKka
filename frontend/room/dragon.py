"""AI 코치 우심이의 성장 단계와 레벨 40부터 고르는 디자인."""
from django.templatetags.static import static

DESIGN_LEVEL = 40

DRAGON_STAGES = {
    "egg": {"label": "알", "min_level": 1, "image": "egg.png"},
    "baby": {"label": "아기 용", "min_level": 5, "image": "baby.png"},
    "dragon": {"label": "성장한 용", "min_level": 10, "image": "dragon.png"},
}

DRAGON_DESIGNS = {
    "usim": {"label": "우심운까", "image": "usim.png", "price": 0, "free": True},
    "pink": {"label": "핑크 용", "image": "pink.png", "price": 0, "free": True},
    "blue": {"label": "파란 용", "image": "blue.png", "price": 0, "free": True},
}


def dragon_level(member):
    progress = getattr(member, "workout_progress", None)
    return progress.level if progress else 1


def _image_url(option):
    return static(f"assets/images/dragon/{option['image']}")


def _stage_for(level):
    return [key for key, stage in DRAGON_STAGES.items() if level >= stage["min_level"]][-1]


def character_payload(member):
    level = dragon_level(member)
    selectable = level >= DESIGN_LEVEL
    selected = member.selected_dragon_design if selectable else ""
    # 구매 기능이 없으므로 유료 디자인은 골라져 있어도 쓰지 않고 성장 단계 그림을 보여준다.
    if selected in DRAGON_DESIGNS and DRAGON_DESIGNS[selected]["free"]:
        stage, image_key, current = "final", selected, DRAGON_DESIGNS[selected]
    else:
        stage = image_key = _stage_for(level)
        current = DRAGON_STAGES[stage]
    return {
        "level": level,
        "stage": stage,
        "stage_label": current["label"],
        "image_key": image_key,
        "image_url": _image_url(current),
        "selected_design": selected,
        "selection_available": selectable,
        "options": [
            {
                "key": key,
                "label": option["label"],
                "image_url": _image_url(option),
                "price": option["price"],
                "locked": not option["free"] or not selectable,
                "required_level": DESIGN_LEVEL,
                "selected": selected == key,
            }
            for key, option in DRAGON_DESIGNS.items()
        ],
        "stage_images": [
            {"key": key, "label": stage_info["label"], "image_url": _image_url(stage_info), "min_level": stage_info["min_level"]}
            for key, stage_info in DRAGON_STAGES.items()
        ],
    }
