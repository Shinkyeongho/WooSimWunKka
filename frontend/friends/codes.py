"""회원마다 하나씩 갖는 친구 코드."""
from ..models import Member, generate_friend_code


def ensure_friend_code(member: Member) -> None:
    """친구 코드가 생기기 전에 가입한 회원에게 코드를 만들어 준다."""
    if not member.friend_code:
        member.friend_code = generate_friend_code()
        member.save(update_fields=["friend_code", "updated_at"])
