from __future__ import annotations

import base64
import re
import shutil
import subprocess
import tempfile
import sys
from pathlib import Path
from typing import Any
import zipfile


ROOT = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parents[2]))
RUNTIME_SOURCE = ROOT / "src" / "installer_runtime.cs"


def safe_name(value: str) -> str:
    result = re.sub(r"[^A-Za-z0-9._-]+", "_", value.strip())
    return result.strip("._-") or "Application"


def find_csharp_compiler() -> str | None:
    candidates = [
        shutil.which("csc.exe"),
        shutil.which("csc"),
        r"C:\Windows\Microsoft.NET\Framework64\v4.0.30319\csc.exe",
        r"C:\Windows\Microsoft.NET\Framework\v4.0.30319\csc.exe",
    ]
    for candidate in candidates:
        if candidate and Path(candidate).is_file():
            return str(candidate)
    return None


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


def _config_text(config: dict[str, Any]) -> str:
    rows = []
    for key, value in config.items():
        raw = "1" if value is True else "0" if value is False else str(value)
        rows.append(key + "=" + base64.b64encode(raw.encode("utf-8")).decode("ascii"))
    return "\n".join(rows) + "\n"


def build_setup_exe(project: dict[str, Any]) -> Path:
    name = str(project.get("app_name", "")).strip()
    if not name:
        raise ValueError("Vui lòng nhập tên phần mềm.")
    source = Path(str(project.get("source_path", "")).strip()).expanduser()
    if not source.exists():
        raise ValueError("Thư mục hoặc file nguồn không tồn tại.")
    if not RUNTIME_SOURCE.is_file():
        raise FileNotFoundError("Thiếu mã nguồn bộ máy cài đặt riêng.")

    compiler = find_csharp_compiler()
    if not compiler:
        raise FileNotFoundError(
            "Không tìm thấy trình biên dịch C# của Windows .NET Framework. "
            "Hãy kiểm tra .NET Framework 4.x trên máy tạo bộ cài."
        )

    output = Path(str(project.get("output_dir") or (Path.home() / "Desktop"))).expanduser()
    output.mkdir(parents=True, exist_ok=True)
    app_icon = Path(project["app_icon"]) if project.get("app_icon") else None
    setup_icon = Path(project["setup_icon"]) if project.get("setup_icon") else None
    if not setup_icon or not setup_icon.is_file():
        setup_icon = app_icon if app_icon and app_icon.is_file() else ROOT / "assets" / "smart_setup_builder.ico"

    config = {
        "app_name": name,
        "version": str(project.get("version") or "1.0.0"),
        "publisher": str(project.get("publisher") or ""),
        "description": str(project.get("description") or ""),
        "app_exe": str(project.get("app_exe") or "").strip(),
        "install_dir": str(project.get("install_dir") or "").strip(),
        "desktop_shortcut": bool(project.get("desktop_shortcut", True)),
        "start_menu_shortcut": bool(project.get("start_menu_shortcut", True)),
        "run_after_install": bool(project.get("run_after_install", True)),
        "allow_change_dir": bool(project.get("allow_change_dir", True)),
        "require_admin": bool(project.get("require_admin", False)),
        "enable_silent": bool(project.get("enable_silent", True)),
        "theme_color": str(project.get("theme_color") or "#167C4A"),
        "show_license": bool(project.get("show_license", False) or str(project.get("license_text") or "").strip()),
        "license_text": str(project.get("license_text") or ""),
    }

    with tempfile.TemporaryDirectory(prefix="SmartSetupBuild_") as temp:
        work = Path(temp)
        payload = work / "payload.zip"
        config_file = work / "setup_config.txt"
        _write_payload(source, payload, app_icon)
        config_file.write_text(_config_text(config), encoding="ascii")

        setup_path = output / ("Setup_" + safe_name(name) + ".exe")
        command = [
            compiler, "/nologo", "/target:winexe", "/platform:anycpu", "/optimize+",
            "/out:" + str(setup_path),
            "/reference:System.Windows.Forms.dll",
            "/reference:System.Drawing.dll",
            "/reference:System.IO.Compression.dll",
            "/reference:System.IO.Compression.FileSystem.dll",
            "/resource:" + str(payload) + ",Payload.zip",
            "/resource:" + str(config_file) + ",SetupConfig.txt",
        ]
        if setup_icon and setup_icon.is_file():
            command.append("/win32icon:" + str(setup_icon))
        for field, resource_name in [("logo_image", "LogoImage"), ("welcome_image", "WelcomeImage")]:
            image_path = Path(str(project.get(field) or ""))
            if image_path.is_file():
                command.append("/resource:" + str(image_path) + "," + resource_name)
        command.append(str(RUNTIME_SOURCE))
        result = subprocess.run(
            command, cwd=str(ROOT), capture_output=True, text=True,
            encoding="utf-8", errors="replace",
        )
        if result.returncode != 0 or not setup_path.is_file():
            details = (result.stdout or "") + "\n" + (result.stderr or "")
            raise RuntimeError("Biên dịch bộ cài độc lập thất bại.\n\n" + details[-10000:])
        return setup_path
