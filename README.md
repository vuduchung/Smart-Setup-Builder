# Smart Setup Builder

Ứng dụng Windows tạo bộ cài đặt `.exe` chuyên nghiệp bằng Inno Setup.

## Tính năng V1
- Thông tin phần mềm: tên, phiên bản, nhà phát hành.
- Chọn thư mục nguồn hoặc một file EXE.
- Chọn thư mục xuất bộ cài.
- Cấu hình thư mục cài đặt, shortcut Desktop và Start Menu.
- Chọn file biểu tượng ICO cho ứng dụng và bộ cài.
- Lưu/mở cấu hình dự án JSON.
- Sinh script Inno Setup và biên dịch Setup.exe.

## Build trên Windows
1. Cài Windows 10/11 64-bit.
2. Chạy `BUILD.bat`. Script tự tạo môi trường Python và cài thư viện.
3. Sau khi build, chạy `dist\SmartSetupBuilder.exe`.

Lần build đầu cần Internet để tải Python packages. Inno Setup Compiler cần được cài riêng (ISCC.exe). Nếu chưa có, ứng dụng vẫn cho phép tạo và lưu script .iss; cài Inno Setup để biên dịch Setup.exe.

## Công nghệ
- Python 3.11+
- PySide6
- PyInstaller
- Inno Setup 6+

## Icon
Đặt icon ứng dụng tại `assets\smart_setup_builder.ico`. BUILD.bat nhúng icon này vào SmartSetupBuilder.exe. Icon bộ cài do người dùng chọn trong giao diện.

## Ghi chú
V1 hỗ trợ đóng gói thư mục ứng dụng hoặc một file EXE. Bộ cài được sinh bằng Inno Setup; cần kiểm thử trên máy Windows sạch trước khi phân phối rộng rãi.
