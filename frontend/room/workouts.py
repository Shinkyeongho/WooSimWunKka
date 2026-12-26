"""운동 칼로리 기록, 되돌리기, 초기화."""
from __future__ import annotations

from django.utils import timezone

from ..friends.codes import ensure_friend_code
from ..models import Member, WorkoutProgress
from .progression import clamp_calories, level_for_calories
from .skins import DEFAULT_SKIN

MAX_ENTRIES = 30


class NothingToUndo(Exception):
    """되돌릴 기록이 없거나 칼로리 값을 읽을 수 없을 때."""


def _entries(progress: WorkoutProgress | None) -> list:
    return progress.entries if progress and isinstance(progress.entries, list) else []


def _save(progress: WorkoutProgress, total: int, entries: list) -> None:
    progress.total_calories, progress.entries = total, entries
    progress.save(update_fields=["total_calories", "entries", "updated_at"])


def saved_calories(member: Member) -> int:
    """운동 기록이 아직 없는 회원은 0."""
    progress = getattr(member, "workout_progress", None)
    return clamp_calories(progress.total_calories) if progress else 0


def progress_payload(member: Member) -> dict:
    ensure_friend_code(member)
    progress, _ = WorkoutProgress.objects.get_or_create(member=member)
    total = clamp_calories(progress.total_calories)
    return {
        "friend_code": member.friend_code,
        "total_calories": total,
        "level": level_for_calories(total),
        "entries": _entries(progress),
    }


def add_calories(member: Member, amount: int) -> None:
    progress, _ = WorkoutProgress.objects.get_or_create(member=member)
    entry = {"calories": amount, "created_at": timezone.now().isoformat()}
    entries = [entry, *_entries(progress)]
    _save(progress, clamp_calories(progress.total_calories) + amount, entries[:MAX_ENTRIES])


def undo_last(member: Member) -> None:
    progress = WorkoutProgress.objects.filter(member=member).first()
    entries = _entries(progress)
    if not entries:
        raise NothingToUndo("되돌릴 최근 운동 기록이 없습니다.")
    latest = entries[0] if isinstance(entries[0], dict) else {}
    try:
        amount = int(latest.get("calories", 0))
    except (TypeError, ValueError):
        amount = 0
    if amount <= 0:
        raise NothingToUndo("최근 운동 기록의 칼로리 값을 확인할 수 없습니다.")
    _save(progress, max(0, clamp_calories(progress.total_calories) - amount), entries[1:MAX_ENTRIES])


def reset(member: Member) -> None:
    """누적 운동량과 캐릭터 스킨을 LV.1 상태로 되돌린다."""
    progress, _ = WorkoutProgress.objects.get_or_create(member=member)
    _save(progress, 0, [])
    room_state = member.room_state if isinstance(member.room_state, dict) else {}
    member.room_state = {**room_state, "characterSkin": DEFAULT_SKIN}
    member.save(update_fields=["room_state", "updated_at"])
