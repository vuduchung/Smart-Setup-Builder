from __future__ import annotations

import json
import re
import shutil
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[2]
RUNTIME_SCRIPT = ROOT / "src" / "installer_runtime.py"


def safe_name(value: str) -> str:
    result = re.sub(r"[^A-Za-z0-9._-]+", "_", value.strip())
    return result.strip("._-") or "Application"


def _write_payload(source: Path, archive: Path, app_icon: Path | None) -> None:
    with zipfile.ZipFile(archive, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9) as zf:
        if source.is_dir():
            for item in source.rglob("*"):
                if item.is_file():
                    zf.write(item, item.relative_to(source).as_posix())
        else:
            zf.write(source, source.name)
        if app_icon and app_icon.is_file():
            zf.write(app_icon, "_smartsetup_app.ico")


def build_setup_exe(project: dict[str, Any]) -> Path:
    name = str(project.get("app_name", "")).strip()
    if not name:
        raise ValueError("Vui lòng nhập tên phần mềm.")
    source = Path(str(project.get("source_path", "")).strip()).expanduser()
    if not source.exists():
        raise ValueError("Thư mục hoặc file nguồn không tồn tại.")
    if not RUNTIME_SCRIPT.is_file():
        raise FileNotFoundError(f"Thiếu bộ máy cài đặt riêng: {RUNTIME_SCRIPT}")

    output = Path(str(project.get("output_dir") or (Path.home() / "Desktop"))).expanduser()
    output.mkdir(parents=True, exist_ok=True)
    app_icon = Path(project["app_icon"]) if project.get("app_icon") else None
    setup_icon = Path(project["setup_icon"]) if project.get("setup_icon") else None
    if not setup_icon or not setup_icon.is_file():
        setup_icon = ROOT / "assets" / "smart_setup_builder.ico"

    config = {
        "app_name": name,
        "version": str(project.get("version") or "1.0.0"),
        "publisher": str(project.get("publisher") or ""),
        "description": str(project.get("description") or ""),
        "app_exe": str(project.get("app_exe") or "").strip(),
        "desktop_shortcut": bool(project.get("desktop_shortcut", True)),
        "start_menu_shortcut": bool(project.get("start_menu_shortcut", True)),
        "run_after_install": bool(project.get("run_after_install", True)),
        "allow_change_dir": bool(project.get("allow_change_dir", True)),
        "require_admin": bool(project.get("require_admin", False)),
    }
    with tempfile.TemporaryDirectory(prefix="SmartSetupBuild_") as temp:
        work = Path(temp)
        payload = work / "payload.zip"
        config_file = work / "setup_config.json"
        _write_payload(source, payload, app_icon)
        config_file.write_text(json.dumps(config, ensure_ascii=False), encoding="utf-8")

        command = [
            sys.executable, "-m", "PyInstaller",
            "--noconfirm", "--clean", "--onefile", "--windowed",
            "--name", "Setup_" + safe_name(name),
            "--distpath", str(output),
            "--workpath", str(work / "build"),
            "--specpath", str(work),
            "--add-data", f"{payload};.",
            "--add-data", f"{config_file};.",
            "--collect-all", "PySide6",
        ]
        if setup_icon and setup_icon.is_file():
            command += ["--icon", str(setup_icon)]
        command.append(str(RUNTIME_SCRIPT))
        result = subprocess.run(
            command,
            cwd=str(ROOT),
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
        )
        if result.returncode != 0:
            details = (result.stdout or "") + "\n" + (result.stderr or "")
            raise RuntimeError("Không biên dịch được bộ cài riêng.\n\n" + details[-10000:])
        return output / ("Setup_" + safe_name(name) + ".exe")
