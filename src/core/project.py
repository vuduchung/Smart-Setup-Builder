from __future__ import annotations

import json
from pathlib import Path
from typing import Any


DEFAULTS: dict[str, Any] = {
    "app_name": "",
    "version": "1.0.0",
    "publisher": "",
    "description": "",
    "source_path": "",
    "output_dir": "",
    "install_dir": "{autopf}\\{#MyAppName}",
    "app_exe": "",
    "app_icon": "",
    "setup_icon": "",
    "desktop_shortcut": True,
    "start_menu_shortcut": True,
    "run_after_install": True,
    "allow_change_dir": True,
    "require_admin": True,
}


def new_project() -> dict[str, Any]:
    return DEFAULTS.copy()


def load_project(path: str | Path) -> dict[str, Any]:
    with Path(path).open("r", encoding="utf-8") as stream:
        data = json.load(stream)
    if not isinstance(data, dict):
        raise ValueError("Tệp dự án không hợp lệ.")
    project = new_project()
    project.update(data)
    return project


def save_project(path: str | Path, data: dict[str, Any]) -> None:
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    temporary = target.with_suffix(target.suffix + ".tmp")
    temporary.write_text(
        json.dumps(data, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    temporary.replace(target)
