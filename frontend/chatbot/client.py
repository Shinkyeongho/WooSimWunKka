"""OpenAI 호출. API 키는 Django 서버에만 있고 브라우저로 내보내지 않는다."""
from __future__ import annotations

import os

try:
    from openai import OpenAI
except ImportError:  # 패키지를 설치하기 전에도 Django는 켜지고, 챗봇만 이유를 알려준다.
    OpenAI = None

DEFAULT_MODEL = "gpt-5.6-luna"
MAX_OUTPUT_TOKENS = int(os.environ.get("OPENAI_CHAT_MAX_OUTPUT_TOKENS", "700"))
TIMEOUT = 30.0


def openai_key() -> str:
    """키나 패키지가 없으면 사용자에게 보여줄 이유를 RuntimeError로 낸다."""
    api_key = os.environ.get("OPENAI_API_KEY") or os.environ.get("GPT_API_KEY")
    if not api_key:
        raise RuntimeError("OPENAI_API_KEY가 설정되지 않았습니다.")
    if OpenAI is None:
        raise RuntimeError("openai 패키지가 설치되지 않았습니다. requirements.txt를 다시 설치해 주세요.")
    return api_key


def ask(api_key: str, instructions: str, prompt: str) -> str:
    response = OpenAI(api_key=api_key, timeout=TIMEOUT, max_retries=1).responses.create(
        model=os.environ.get("OPENAI_CHAT_MODEL", DEFAULT_MODEL),
        instructions=instructions,
        input=prompt,
        max_output_tokens=MAX_OUTPUT_TOKENS,
        store=False,
    )
    reply = str(getattr(response, "output_text", "") or "").strip()
    if not reply:
        raise RuntimeError("AI 응답이 비어 있습니다. 잠시 후 다시 시도해 주세요.")
    return reply
