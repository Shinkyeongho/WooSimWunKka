"""`.env` 파일 읽기. Django 없이 실행하는 수집 명령에서도 쓴다."""
from __future__ import annotations

import os
from pathlib import Path


def load_env_file(path: Path | str) -> None:
    """이미 있는 환경변수는 그대로 두고, 없는 값만 파일에서 채운다."""
    env_path = Path(path)
    if not env_path.exists():
        return
    for line in env_path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        name, value = line.split("=", 1)
        os.environ.setdefault(name.strip(), value.strip().strip('"').strip("'"))
