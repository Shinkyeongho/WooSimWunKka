"""폴더와 파일이 서로를 부르는 방향: 공통 코드는 위쪽을 모르고, 파일끼리 돌아가며 부르지 않는다."""
import ast
import re
from pathlib import Path

from django.test import SimpleTestCase

APP = Path(__file__).resolve().parents[1]
SCRIPTS = APP / "static" / "assets" / "js"
NOT_APP_CODE = {"migrations", "tests", "static", "templates"}


def python_imports() -> dict[str, set[str]]:
    """앱 안의 파일 → 그 파일이 부르는 앱 안의 파일. 이름은 'room/views' 모양이다."""
    files = {
        path.relative_to(APP).with_suffix("").as_posix(): path
        for path in APP.rglob("*.py")
        if path.relative_to(APP).parts[0] not in NOT_APP_CODE
    }
    found = {}
    for name, path in files.items():
        folder = name.split("/")[:-1]
        found[name] = set()
        for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
            if not isinstance(node, ast.ImportFrom):
                continue
            module = (node.module or "").split(".") if node.module else []
            if node.level:
                module = folder[: len(folder) - node.level + 1] + module
            elif module[:1] == ["frontend"]:
                module = module[1:]
            else:
                continue
            candidates = {"/".join([*module, alias.name]) for alias in node.names} | {"/".join(module)}
            found[name] |= candidates & files.keys()
    return found


def script_imports() -> dict[str, set[str]]:
    found = {}
    for path in SCRIPTS.rglob("*.js"):
        targets = re.findall(r'^(?:import|\}) .*from "(\.[^"]+)"', path.read_text(encoding="utf-8"), flags=re.M)
        found[path.relative_to(SCRIPTS).as_posix()] = {
            (path.parent / target).resolve().relative_to(SCRIPTS.resolve()).as_posix() for target in targets
        }
    return found


def first_cycle(imports: dict[str, set[str]]) -> list[str]:
    done = set()

    def visit(name, trail):
        if name in trail:
            return [*trail[trail.index(name):], name]
        if name in done:
            return []
        for target in sorted(imports[name]):
            if cycle := visit(target, [*trail, name]):
                return cycle
        done.add(name)
        return []

    return next((cycle for name in sorted(imports) if (cycle := visit(name, []))), [])


def used_folders(imports: dict[str, set[str]], folder: str) -> set[str]:
    """folder의 파일들이 부르는 다른 폴더."""
    targets = {target for name, targets in imports.items() if name.startswith(f"{folder}/") for target in targets}
    return {target.split("/")[0] for target in targets} - {folder}


class LayerTests(SimpleTestCase):
    def test_no_circular_imports(self):
        self.assertEqual(first_cycle(python_imports()), [])
        self.assertEqual(first_cycle(script_imports()), [])

    def test_shared_code_does_not_know_the_features(self):
        python, scripts = python_imports(), script_imports()
        self.assertEqual(used_folders(python, "common"), set())
        self.assertEqual(used_folders(python, "public_data"), set())
        self.assertEqual(used_folders(scripts, "core"), set())
        self.assertEqual(used_folders(scripts, "data"), {"core"})

    def test_collectors_run_without_django(self):
        """수집 명령은 Django 설정 없이 실행한다."""
        for path in [*(APP / "public_data").glob("*.py"), APP / "common" / "env.py", APP / "collector.py"]:
            with self.subTest(path.name):
                self.assertNotRegex(path.read_text(encoding="utf-8"), r"(?m)^\s*(from|import) django")

    def test_every_script_is_loaded_by_a_page(self):
        imports = script_imports()
        templates = "".join(path.read_text(encoding="utf-8") for path in (APP / "templates").rglob("*.html"))
        loaded = {name for name in imports if f"assets/js/{name}" in templates}
        waiting = list(loaded)
        while waiting:
            new = imports[waiting.pop()] - loaded
            loaded |= new
            waiting.extend(new)
        self.assertEqual(loaded, imports.keys())
