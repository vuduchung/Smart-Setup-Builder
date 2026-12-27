from __future__ import annotations

import sys
from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtGui import QIcon, QAction
from PySide6.QtWidgets import (
    QApplication, QCheckBox, QComboBox, QFileDialog, QFormLayout,
    QFrame, QGridLayout, QHBoxLayout, QLabel, QLineEdit, QMainWindow,
    QMessageBox, QPushButton, QTabWidget, QTextEdit, QVBoxLayout, QWidget,
)

ROOT = Path(__file__).resolve().parent.parent
ASSETS = ROOT / "assets"

from core.project import load_project, new_project, save_project
from core.installer_engine import build_setup_exe


class SetupBuilder(QMainWindow):
    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle("Smart Setup Builder")
        self.resize(1040, 720)
        self.project = new_project()
        self.project_file: Path | None = None
        self._make_ui()
        self._apply_theme()
        self._sync_status()

    def _make_ui(self) -> None:
        central = QWidget()
        root = QVBoxLayout(central)
        root.setContentsMargins(20, 18, 20, 16)
        root.setSpacing(14)

        header = QHBoxLayout()
        brand = QVBoxLayout()
        title = QLabel("Smart Setup Builder")
        title.setObjectName("title")
        subtitle = QLabel("Tạo bộ cài đặt Windows chuyên nghiệp")
        subtitle.setObjectName("subtitle")
        brand.addWidget(title)
        brand.addWidget(subtitle)
        header.addLayout(brand)
        header.addStretch()
        self.status = QLabel("Sẵn sàng")
        self.status.setObjectName("status")
        header.addWidget(self.status)
        root.addLayout(header)

        self.tabs = QTabWidget()
        root.addWidget(self.tabs, 1)
        self._tab_information()
        self._tab_install()
        self._tab_icons()
        self._tab_appearance()
        self._tab_advanced()

        buttons = QHBoxLayout()
        self.new_btn = QPushButton("Dự án mới")
        self.open_btn = QPushButton("Mở dự án")
        self.save_btn = QPushButton("Lưu dự án")
        self.preview_btn = QPushButton("Xem script")
        self.build_btn = QPushButton("TẠO FILE SETUP")
        self.build_btn.setObjectName("primary")
        for button, handler in [
            (self.new_btn, self.new_project),
            (self.open_btn, self.open_project),
            (self.save_btn, self.save_project),
            (self.preview_btn, self.preview_script),
            (self.build_btn, self.build_setup),
        ]:
            button.clicked.connect(handler)
            buttons.addWidget(button)
        buttons.addStretch()
        root.addLayout(buttons)

        hint = QLabel("Bước 1: nhập thông tin và chọn thư mục phần mềm. Sau đó cấu hình cài đặt và biểu tượng.")
        hint.setObjectName("hint")
        root.addWidget(hint)
        self.setCentralWidget(central)

        icon_path = ASSETS / "smart_setup_builder.ico"
        if icon_path.exists():
            self.setWindowIcon(QIcon(str(icon_path)))

    def _field(self, layout: QFormLayout, label: str, widget: QWidget) -> None:
        layout.addRow(label, widget)

    def _path_row(self, edit: QLineEdit, caption: str, callback) -> QWidget:
        row = QWidget()
        line = QHBoxLayout(row)
        line.setContentsMargins(0, 0, 0, 0)
        line.addWidget(edit, 1)
        btn = QPushButton(caption)
        btn.clicked.connect(callback)
        line.addWidget(btn)
        return row

    def _tab_information(self) -> None:
        page = QWidget()
        outer = QVBoxLayout(page)
        form = QFormLayout()
        form.setHorizontalSpacing(20)
        form.setVerticalSpacing(14)
        self.name = QLineEdit()
        self.name.setPlaceholderText("Ví dụ: My Photo Editor")
        self.version = QLineEdit("1.0.0")
        self.publisher = QLineEdit()
        self.description = QTextEdit()
        self.description.setMaximumHeight(76)
        self.source = QLineEdit()
        self.output = QLineEdit()
        self._field(form, "Tên phần mềm *", self.name)
        self._field(form, "Phiên bản", self.version)
        self._field(form, "Nhà phát hành", self.publisher)
        self._field(form, "Mô tả", self.description)
        source_row = QWidget()
        source_layout = QHBoxLayout(source_row)
        source_layout.setContentsMargins(0, 0, 0, 0)
        source_layout.addWidget(self.source, 1)
        self.folder_btn = QPushButton("Chọn thư mục...")
        self.folder_btn.clicked.connect(self.choose_source_folder)
        self.exe_btn = QPushButton("Chọn file EXE...")
        self.exe_btn.clicked.connect(self.choose_source_exe)
        source_layout.addWidget(self.folder_btn)
        source_layout.addWidget(self.exe_btn)
        self._field(form, "Thư mục / file EXE *", source_row)
        self._field(form, "Lưu Setup tại *", self._path_row(self.output, "Chọn...", self.choose_output))
        outer.addLayout(form)
        outer.addStretch()
        note = QLabel("Chọn thư mục để đóng gói toàn bộ ứng dụng, hoặc chọn trực tiếp một file EXE. Hai lựa chọn luôn hiển thị, không cần Cancel.")
        note.setObjectName("hint")
        outer.addWidget(note)
        self.tabs.addTab(page, "1. Phần mềm")

    def _tab_install(self) -> None:
        page = QWidget()
        outer = QVBoxLayout(page)
        form = QFormLayout()
        self.install_dir = QLineEdit(r"{autopf}\{#MyAppName}")
        self.app_exe = QLineEdit()
        self.allow_dir = QCheckBox("Cho phép người dùng chọn đường dẫn cài đặt")
        self.allow_dir.setChecked(True)
        self.desktop = QCheckBox("Tạo biểu tượng ngoài Desktop")
        self.desktop.setChecked(True)
        self.start_menu = QCheckBox("Tạo shortcut trong Start Menu")
        self.start_menu.setChecked(True)
        self.run_after = QCheckBox("Chạy phần mềm sau khi cài đặt")
        self.run_after.setChecked(True)
        self._field(form, "Thư mục cài mặc định", self.install_dir)
        self._field(form, "File EXE khởi chạy (trong thư mục cài)", self.app_exe)
        outer.addLayout(form)
        for cb in [self.allow_dir, self.desktop, self.start_menu, self.run_after]:
            outer.addWidget(cb)
        outer.addStretch()
        self.tabs.addTab(page, "2. Cài đặt")

    def _tab_icons(self) -> None:
        page = QWidget()
        outer = QVBoxLayout(page)
        form = QFormLayout()
        self.app_icon = QLineEdit()
        self.setup_icon = QLineEdit()
        self._field(form, "Icon ứng dụng / Uninstaller (.ico)", self._path_row(self.app_icon, "Chọn ICO...", lambda: self.choose_icon(self.app_icon)))
        self._field(form, "Icon file Setup.exe (.ico)", self._path_row(self.setup_icon, "Chọn ICO...", lambda: self.choose_icon(self.setup_icon)))
        outer.addLayout(form)
        preview = QLabel("ICO được dùng cho EXE ứng dụng và/hoặc file Setup khi biên dịch.")
        preview.setObjectName("hint")
        outer.addWidget(preview)
        outer.addStretch()
        self.tabs.addTab(page, "3. Biểu tượng")

    def _tab_appearance(self) -> None:
        page = QWidget()
        outer = QVBoxLayout(page)
        form = QFormLayout()
        self.theme_color = QLineEdit("#167C4A")
        self.logo_image = QLineEdit()
        self.welcome_image = QLineEdit()
        self.show_license = QCheckBox("Yêu cầu người dùng đồng ý điều khoản trước khi cài")
        self.license_text = QTextEdit()
        self.license_text.setPlaceholderText("Nhập điều khoản sử dụng, bản quyền hoặc ghi chú cài đặt...")
        self.license_text.setMinimumHeight(150)
        self._field(form, "Màu nút chính (HEX)", self.theme_color)
        self._field(form, "Logo nhà phát hành", self._path_row(self.logo_image, "Chọn ảnh...", lambda: self.choose_image(self.logo_image)))
        self._field(form, "Ảnh chào mừng / banner", self._path_row(self.welcome_image, "Chọn ảnh...", lambda: self.choose_image(self.welcome_image)))
        outer.addLayout(form)
        outer.addWidget(self.show_license)
        self.license_text.textChanged.connect(
            lambda: self.show_license.setChecked(True) if self.license_text.toPlainText().strip() and not self.show_license.isChecked() else None
        )
        outer.addWidget(QLabel("Điều khoản hiển thị trong hộp thoại trước khi cài đặt (có nội dung sẽ tự bật yêu cầu đồng ý):"))
        outer.addWidget(self.license_text, 1)
        note = QLabel("Hỗ trợ PNG, JPG, BMP. Ảnh và màu sắc được nhúng vào Setup.exe.")
        note.setObjectName("hint")
        outer.addWidget(note)
        self.tabs.addTab(page, "4. Giao diện")

    def _tab_advanced(self) -> None:
        page = QWidget()
        outer = QVBoxLayout(page)
        self.admin = QCheckBox("Yêu cầu quyền Administrator khi cài đặt")
        self.admin.setChecked(True)
        self.enable_silent = QCheckBox("Cho phép cài đặt im lặng (Silent Install)")
        self.enable_silent.setChecked(True)
        outer.addWidget(self.admin)
        outer.addWidget(self.enable_silent)
        silent_hint = QLabel("Khi bật, người dùng có thể chạy Setup.exe /S hoặc Setup.exe --silent để cài không hiện giao diện. Có thể dùng --accept-license nếu bộ cài có điều khoản.")
        silent_hint.setObjectName("hint")
        silent_hint.setWordWrap(True)
        outer.addWidget(silent_hint)
        outer.addWidget(QLabel("Bộ cài tự giải nén dữ liệu ZIP tích hợp bên trong, không cần Inno Setup."))
        outer.addWidget(QLabel("Tính năng mật khẩu, Registry, lệnh trước/sau cài đặt và Silent Install sẽ được mở rộng ở bản tiếp theo."))
        outer.addStretch()
        self.tabs.addTab(page, "5. Nâng cao")

    def _apply_theme(self) -> None:
        self.setStyleSheet("""
            QMainWindow { background: #f4f6fa; }
            QWidget { color: #202938; font-size: 10pt; }
            QLabel#title { font-size: 22pt; font-weight: 700; color: #17243a; }
            QLabel#subtitle, QLabel#hint { color: #64748b; }
            QLabel#status { color: #18794e; background: #e6f6ed; padding: 8px 14px; border-radius: 10px; }
            QTabWidget::pane { background: white; border: 1px solid #dce3ec; border-radius: 10px; }
            QTabBar::tab { background: #e9edf4; padding: 11px 18px; margin-right: 4px; border-top-left-radius: 7px; border-top-right-radius: 7px; }
            QTabBar::tab:selected { background: white; color: #1769aa; font-weight: 600; }
            QLineEdit, QTextEdit { background: #fff; border: 1px solid #cbd5e1; border-radius: 6px; padding: 9px; min-height: 20px; }
            QPushButton { background: white; border: 1px solid #cbd5e1; border-radius: 7px; padding: 9px 15px; }
            QPushButton:hover { background: #edf4ff; border-color: #8ab4e8; }
            QPushButton#primary { background: #167c4a; color: white; font-weight: 700; border: 0; padding: 12px 24px; }
            QPushButton#primary:hover { background: #11663c; }
            QCheckBox { spacing: 10px; padding: 8px 2px; }
        """)

    def choose_source_folder(self) -> None:
        path = QFileDialog.getExistingDirectory(
            self,
            "Chọn thư mục phần mềm",
            self.source.text().strip() if Path(self.source.text().strip()).is_dir() else str(Path.home()),
            QFileDialog.Option.ShowDirsOnly
        )
        if path:
            self.source.setText(path)

    def choose_source_exe(self) -> None:
        current = Path(self.source.text().strip())
        start_dir = str(current.parent) if current.is_file() else (str(current) if current.is_dir() else str(Path.home()))
        file_path, _ = QFileDialog.getOpenFileName(
            self,
            "Chọn file EXE cần đóng gói",
            start_dir,
            "Tệp thực thi Windows (*.exe);;Tất cả tệp (*.*)"
        )
        if file_path:
            self.source.setText(file_path)
            self.app_exe.setText(Path(file_path).name)
            self.tabs.setCurrentIndex(1)

    def choose_output(self) -> None:
        path = QFileDialog.getExistingDirectory(self, "Chọn thư mục lưu Setup")
        if path:
            self.output.setText(path)

    def choose_icon(self, target: QLineEdit) -> None:
        path, _ = QFileDialog.getOpenFileName(self, "Chọn biểu tượng", "", "Icon (*.ico)")
        if path:
            target.setText(path)

    def choose_image(self, target: QLineEdit) -> None:
        path, _ = QFileDialog.getOpenFileName(self, "Chọn hình ảnh giao diện", "", "Images (*.png *.jpg *.jpeg *.bmp)")
        if path:
            target.setText(path)

    def _collect(self) -> dict:
        return {
            "app_name": self.name.text().strip(),
            "version": self.version.text().strip() or "1.0.0",
            "publisher": self.publisher.text().strip(),
            "description": self.description.toPlainText().strip(),
            "source_path": self.source.text().strip(),
            "output_dir": self.output.text().strip(),
            "install_dir": self.install_dir.text().strip(),
            "app_exe": self.app_exe.text().strip(),
            "app_icon": self.app_icon.text().strip(),
            "setup_icon": self.setup_icon.text().strip(),
            "theme_color": self.theme_color.text().strip() or "#167C4A",
            "logo_image": self.logo_image.text().strip(),
            "welcome_image": self.welcome_image.text().strip(),
            "show_license": self.show_license.isChecked() or bool(self.license_text.toPlainText().strip()),
            "license_text": self.license_text.toPlainText(),
            "allow_change_dir": self.allow_dir.isChecked(),
            "desktop_shortcut": self.desktop.isChecked(),
            "start_menu_shortcut": self.start_menu.isChecked(),
            "run_after_install": self.run_after.isChecked(),
            "require_admin": self.admin.isChecked(),
            "enable_silent": self.enable_silent.isChecked(),
        }

    def _apply_project(self, data: dict) -> None:
        self.name.setText(str(data.get("app_name", "")))
        self.version.setText(str(data.get("version", "1.0.0")))
        self.publisher.setText(str(data.get("publisher", "")))
        self.description.setPlainText(str(data.get("description", "")))
        self.source.setText(str(data.get("source_path", "")))
        self.output.setText(str(data.get("output_dir", "")))
        self.install_dir.setText(str(data.get("install_dir", r"{autopf}\{#MyAppName}")))
        self.app_exe.setText(str(data.get("app_exe", "")))
        self.app_icon.setText(str(data.get("app_icon", "")))
        self.setup_icon.setText(str(data.get("setup_icon", "")))
        self.theme_color.setText(str(data.get("theme_color", "#167C4A")))
        self.logo_image.setText(str(data.get("logo_image", "")))
        self.welcome_image.setText(str(data.get("welcome_image", "")))
        self.show_license.setChecked(bool(data.get("show_license", False)))
        self.license_text.setPlainText(str(data.get("license_text", "")))
        self.allow_dir.setChecked(bool(data.get("allow_change_dir", True)))
        self.desktop.setChecked(bool(data.get("desktop_shortcut", True)))
        self.start_menu.setChecked(bool(data.get("start_menu_shortcut", True)))
        self.run_after.setChecked(bool(data.get("run_after_install", True)))
        self.admin.setChecked(bool(data.get("require_admin", True)))
        self.enable_silent.setChecked(bool(data.get("enable_silent", True)))

    def _sync_status(self) -> None:
        self.status.setText("Bộ máy cài đặt riêng: Sẵn sàng")

    def new_project(self) -> None:
        answer = QMessageBox.question(self, "Dự án mới", "Tạo dự án mới? Hãy lưu dự án hiện tại trước nếu cần.")
        if answer == QMessageBox.StandardButton.Yes:
            self.project = new_project()
            self.project_file = None
            self._apply_project(self.project)

    def save_project(self) -> None:
        path = self.project_file
        if path is None:
            selected, _ = QFileDialog.getSaveFileName(self, "Lưu dự án", "SetupProject.ssb.json", "Smart Setup Project (*.ssb.json)")
            if not selected:
                return
            path = Path(selected)
        try:
            save_project(path, self._collect())
            self.project_file = path
            QMessageBox.information(self, "Đã lưu", f"Đã lưu dự án:\n{path}")
        except Exception as exc:
            QMessageBox.critical(self, "Lỗi lưu dự án", str(exc))

    def open_project(self) -> None:
        path, _ = QFileDialog.getOpenFileName(self, "Mở dự án", "", "Smart Setup Project (*.json)")
        if not path:
            return
        try:
            data = load_project(path)
            self._apply_project(data)
            self.project_file = Path(path)
        except Exception as exc:
            QMessageBox.critical(self, "Không mở được dự án", str(exc))

    def preview_script(self) -> None:
        data = self._collect()
        source = Path(data["source_path"]) if data["source_path"] else None
        if not data["app_name"] or not source or not source.exists():
            QMessageBox.warning(self, "Thiếu thông tin", "Hãy nhập tên phần mềm và chọn thư mục/file nguồn hợp lệ.")
            return
        QMessageBox.information(
            self,
            "Bộ cài độc lập",
            "Smart Setup Builder sẽ tạo một file Setup.exe tự giải nén, "
            "có giao diện cài đặt riêng, không cần Inno Setup hoặc phần mềm hỗ trợ bên ngoài."
        )

    def build_setup(self) -> None:
        try:
            data = self._collect()
            self.status.setText("Đang tạo bộ cài độc lập...")
            QApplication.setOverrideCursor(Qt.CursorShape.WaitCursor)
            QApplication.processEvents()
            setup_path = build_setup_exe(data)
            QMessageBox.information(
                self, "Hoàn tất",
                f"Đã tạo bộ cài độc lập:\n{setup_path}\n\n"
                "File Setup.exe không cần Inno Setup hoặc Python để chạy trên máy cài đặt."
            )
        except Exception as exc:
            QMessageBox.critical(self, "Không tạo được Setup", str(exc))
        finally:
            QApplication.restoreOverrideCursor()
            self._sync_status()


def main() -> int:
    app = QApplication(sys.argv)
    app.setApplicationName("Smart Setup Builder")
    window = SetupBuilder()
    window.show()
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
