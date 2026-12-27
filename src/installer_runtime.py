from __future__ import annotations

import ctypes
import json
import os
import shutil
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtGui import QIcon
from PySide6.QtWidgets import (
    QApplication, QCheckBox, QDialog, QFileDialog, QHBoxLayout, QLabel,
    QLineEdit, QMessageBox, QProgressBar, QPushButton, QVBoxLayout,
)


def resource_path(name: str) -> Path:
    base = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent))
    return base / name


def read_config() -> dict:
    return json.loads(resource_path("setup_config.json").read_text(encoding="utf-8"))


def ps_quote(value: str) -> str:
    return "'" + value.replace("'", "''") + "'"


def create_shortcut(link: Path, target: Path, working_dir: Path, icon: Path | None = None) -> None:
    link.parent.mkdir(parents=True, exist_ok=True)
    script = (
        "$s=New-Object -ComObject WScript.Shell;"
        f"$l=$s.CreateShortcut({ps_quote(str(link))});"
        f"$l.TargetPath={ps_quote(str(target))};"
        f"$l.WorkingDirectory={ps_quote(str(working_dir))};"
        + (f"$l.IconLocation={ps_quote(str(icon))};" if icon and icon.exists() else "")
        + "$l.Save()"
    )
    encoded = __import__("base64").b64encode(script.encode("utf-16le")).decode("ascii")
    subprocess.run(
        ["powershell.exe", "-NoProfile", "-NonInteractive", "-EncodedCommand", encoded],
        check=True, capture_output=True,
    )


def is_admin() -> bool:
    try:
        return bool(ctypes.windll.shell32.IsUserAnAdmin())
    except Exception:
        return False


def elevate_if_needed(config: dict) -> bool:
    if not config.get("require_admin") or is_admin():
        return False
    result = ctypes.windll.shell32.ShellExecuteW(None, "runas", sys.executable, "--install", None, 1)
    if result > 32:
        return True
    raise RuntimeError("Không có quyền Administrator để tiếp tục cài đặt.")


def default_install_dir(config: dict) -> Path:
    if config.get("require_admin"):
        base = Path(os.environ.get("ProgramFiles", r"C:\Program Files"))
    else:
        base = Path(os.environ.get("LOCALAPPDATA", str(Path.home()))) / "Programs"
    return base / config["app_name"]


def remove_registry(config: dict) -> None:
    try:
        import winreg
        key_name = r"Software\Microsoft\Windows\CurrentVersion\Uninstall\SmartSetup_" + config["app_name"]
        winreg.DeleteKey(winreg.HKEY_CURRENT_USER, key_name)
    except Exception:
        pass


def register_uninstall(config: dict, install_dir: Path, uninstaller: Path) -> None:
    try:
        import winreg
        key_name = r"Software\Microsoft\Windows\CurrentVersion\Uninstall\SmartSetup_" + config["app_name"]
        with winreg.CreateKey(winreg.HKEY_CURRENT_USER, key_name) as key:
            winreg.SetValueEx(key, "DisplayName", 0, winreg.REG_SZ, config["app_name"])
            winreg.SetValueEx(key, "DisplayVersion", 0, winreg.REG_SZ, config["version"])
            winreg.SetValueEx(key, "Publisher", 0, winreg.REG_SZ, config.get("publisher", ""))
            winreg.SetValueEx(key, "InstallLocation", 0, winreg.REG_SZ, str(install_dir))
            winreg.SetValueEx(key, "UninstallString", 0, winreg.REG_SZ, f'"{uninstaller}" --uninstall')
            winreg.SetValueEx(key, "DisplayIcon", 0, winreg.REG_SZ, str(uninstaller))
    except Exception:
        pass


def uninstall(config: dict) -> None:
    install_dir = Path(sys.executable).resolve().parent
    name = config["app_name"]
    desktop = Path(os.environ.get("USERPROFILE", str(Path.home()))) / "Desktop" / f"{name}.lnk"
    start_menu = Path(os.environ.get("APPDATA", str(Path.home()))) / "Microsoft" / "Windows" / "Start Menu" / "Programs" / name
    try:
        desktop.unlink(missing_ok=True)
        shutil.rmtree(start_menu, ignore_errors=True)
    except Exception:
        pass
    remove_registry(config)
    batch = Path(tempfile.gettempdir()) / f"smartsetup_remove_{os.getpid()}.bat"
    batch.write_text(
        "@echo off\r\n"
        "timeout /t 2 /nobreak >nul\r\n"
        f'del /f /q "{Path(sys.executable).resolve()}"\r\n'
        f'rmdir /s /q "{install_dir}"\r\n'
        f'del /f /q "%~f0"\r\n',
        encoding="utf-8",
    )
    subprocess.Popen(["cmd.exe", "/c", str(batch)], creationflags=0x08000000)


class Installer(QDialog):
    def __init__(self, config: dict):
        super().__init__()
        self.config = config
        self.setWindowTitle("Cài đặt " + config["app_name"])
        self.setMinimumWidth(600)
        self.setWindowIcon(QIcon(str(resource_path("payload.zip"))))
        layout = QVBoxLayout(self)
        title = QLabel(config["app_name"])
        title.setStyleSheet("font-size:22px;font-weight:700;color:#17243a")
        layout.addWidget(title)
        layout.addWidget(QLabel(f"Phiên bản {config['version']}  •  {config.get('publisher','')}"))
        if config.get("description"):
            layout.addWidget(QLabel(config["description"]))
        layout.addWidget(QLabel("Thư mục cài đặt:"))
        row = QHBoxLayout()
        self.destination = QLineEdit(str(default_install_dir(config)))
        if not config.get("allow_change_dir", True):
            self.destination.setReadOnly(True)
        row.addWidget(self.destination, 1)
        browse = QPushButton("Duyệt...")
        browse.clicked.connect(self.choose_folder)
        browse.setEnabled(config.get("allow_change_dir", True))
        row.addWidget(browse)
        layout.addLayout(row)
        self.desktop = QCheckBox("Tạo biểu tượng trên Desktop")
        self.desktop.setChecked(config.get("desktop_shortcut", True))
        self.start_menu = QCheckBox("Tạo lối tắt trong Start Menu")
        self.start_menu.setChecked(config.get("start_menu_shortcut", True))
        layout.addWidget(self.desktop)
        layout.addWidget(self.start_menu)
        self.progress = QProgressBar()
        self.progress.setVisible(False)
        layout.addWidget(self.progress)
        self.status = QLabel("Sẵn sàng cài đặt.")
        layout.addWidget(self.status)
        buttons = QHBoxLayout()
        buttons.addStretch()
        self.install_btn = QPushButton("Cài đặt")
        self.install_btn.setDefault(True)
        self.install_btn.clicked.connect(self.install)
        self.cancel_btn = QPushButton("Thoát")
        self.cancel_btn.clicked.connect(self.reject)
        buttons.addWidget(self.install_btn)
        buttons.addWidget(self.cancel_btn)
        layout.addLayout(buttons)

    def choose_folder(self):
        folder = QFileDialog.getExistingDirectory(self, "Chọn thư mục cài đặt", self.destination.text())
        if folder:
            self.destination.setText(folder)

    def install(self):
        destination = Path(self.destination.text()).expanduser()
        if not str(destination).strip():
            QMessageBox.warning(self, "Thiếu đường dẫn", "Vui lòng chọn thư mục cài đặt.")
            return
        if destination.exists() and any(destination.iterdir()):
            answer = QMessageBox.question(
                self, "Thư mục đã tồn tại",
                "Thư mục đích không trống. Bạn có muốn tiếp tục cài đặt?",
            )
            if answer != QMessageBox.StandardButton.Yes:
                return
        try:
            self.install_btn.setEnabled(False)
            self.cancel_btn.setEnabled(False)
            self.progress.setVisible(True)
            archive = resource_path("payload.zip")
            with zipfile.ZipFile(archive, "r") as zf:
                members = [m for m in zf.infolist() if not m.is_dir()]
                self.progress.setRange(0, max(1, len(members)))
                destination.mkdir(parents=True, exist_ok=True)
                for index, member in enumerate(members, 1):
                    target = (destination / member.filename).resolve()
                    if destination.resolve() not in target.parents and target != destination.resolve():
                        raise ValueError("Gói cài đặt chứa đường dẫn không an toàn.")
                    target.parent.mkdir(parents=True, exist_ok=True)
                    with zf.open(member) as src, target.open("wb") as dst:
                        shutil.copyfileobj(src, dst)
                    self.progress.setValue(index)
                    self.status.setText(f"Đang cài đặt: {member.filename}")
                    QApplication.processEvents()

            uninstall_exe = destination / "uninstall.exe"
            shutil.copy2(sys.executable, uninstall_exe)
            (destination / "_smartsetup_config.json").write_text(
                json.dumps(self.config, ensure_ascii=False, indent=2), encoding="utf-8"
            )
            app_icon = destination / "_smartsetup_app.ico"
            target = destination / self.config.get("app_exe", "")
            if not target.is_file():
                target = Path(os.environ.get("WINDIR", r"C:\Windows")) / "explorer.exe"
            if self.desktop.isChecked():
                desktop = Path(os.environ.get("USERPROFILE", str(Path.home()))) / "Desktop"
                create_shortcut(desktop / f"{self.config['app_name']}.lnk", target, destination, app_icon)
            start_dir = Path(os.environ.get("APPDATA", str(Path.home()))) / "Microsoft" / "Windows" / "Start Menu" / "Programs" / self.config["app_name"]
            if self.start_menu.isChecked():
                create_shortcut(start_dir / f"{self.config['app_name']}.lnk", target, destination, app_icon)
                create_shortcut(start_dir / "Gỡ cài đặt.lnk", uninstall_exe, destination, uninstall_exe)
            register_uninstall(self.config, destination, uninstall_exe)
            self.status.setText("Cài đặt hoàn tất.")
            self.progress.setValue(self.progress.maximum())
            QMessageBox.information(self, "Hoàn tất", f"Đã cài đặt {self.config['app_name']} tại:\n{destination}")
            if self.config.get("run_after_install") and self.config.get("app_exe"):
                app_path = destination / self.config["app_exe"]
                if app_path.is_file():
                    subprocess.Popen([str(app_path)], cwd=str(destination))
            self.accept()
        except Exception as exc:
            self.install_btn.setEnabled(True)
            self.cancel_btn.setEnabled(True)
            QMessageBox.critical(self, "Cài đặt thất bại", str(exc))


def main() -> int:
    config = read_config()
    if "--uninstall" in sys.argv:
        app = QApplication(sys.argv)
        answer = QMessageBox.question(
            None, "Xác nhận gỡ cài đặt",
            f"Bạn có chắc muốn gỡ {config['app_name']} khỏi máy tính?",
        )
        if answer == QMessageBox.StandardButton.Yes:
            uninstall(config)
        return 0
    if "--install" not in sys.argv and elevate_if_needed(config):
        return 0
    app = QApplication(sys.argv)
    app.setApplicationName(config["app_name"])
    window = Installer(config)
    window.show()
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
