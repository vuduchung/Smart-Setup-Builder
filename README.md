# Smart Setup Builder

Ứng dụng Windows tạo bộ cài đặt .exe độc lập bằng bộ máy cài đặt riêng của dự án. Không sử dụng Inno Setup.

## Tính năng hiện có
- Tên phần mềm, phiên bản, nhà phát hành và mô tả.
- Đóng gói một thư mục ứng dụng hoặc một file EXE.
- Chọn thư mục cài đặt mặc định và cho phép đổi đường dẫn.
- Tạo shortcut Desktop và Start Menu.
- Tạo mục gỡ cài đặt trong Windows Apps/Programs.
- Chọn icon ICO cho file Setup và shortcut ứng dụng.
- Lưu/mở cấu hình dự án JSON.
- Setup.exe tự chứa payload ZIP và giao diện cài đặt Windows Forms.

## Cách hoạt động
Smart Setup Builder tạo gói ZIP từ nội dung nguồn, nhúng gói cùng cấu hình vào một chương trình cài đặt Windows Forms, sau đó biên dịch thành một file Setup.exe. Bộ cài tạo ra không cần Python, PyInstaller hay Inno Setup trên máy đích.

## Build Smart Setup Builder trên Windows
1. Windows 10/11 64-bit.
2. Cài Python 3.11+.
3. Chạy BUILD.bat.
4. Chạy dist\\SmartSetupBuilder.exe.

Lần build đầu cần Internet để tải PySide6 và PyInstaller.

## Tạo Setup.exe từ ứng dụng
Máy dùng để tạo bộ cài cần có trình biên dịch C# của .NET Framework (csc.exe). Smart Setup Builder tự dò compiler ở các vị trí Windows phổ biến. Nếu không có, cần cài .NET Framework Developer Pack/Targeting Pack tương ứng. Máy người dùng cuối chỉ cần Windows có .NET Framework 4.x, không cần cài Inno Setup hoặc Python.

## Công nghệ
- Python + PySide6: giao diện Smart Setup Builder.
- PyInstaller: đóng gói ứng dụng tạo bộ cài.
- C# Windows Forms: runtime cài đặt độc lập.
- ZIP: payload nhúng bên trong Setup.exe.

## Icon
assets\\smart_setup_builder.ico được nhúng vào SmartSetupBuilder.exe. Icon Setup do người dùng chọn được nhúng vào file Setup.exe; icon ứng dụng được đưa vào payload để dùng cho shortcut.

## Giới hạn V1
- Bộ cài hiện hỗ trợ cài đặt thư mục/file, shortcut, mục gỡ cài đặt và chạy ứng dụng sau khi cài.
- Nâng cấp/repair, kiểm tra tiến trình ứng dụng đang chạy, cài driver/dịch vụ, Registry tùy chỉnh, điều khoản và trang wizard nhiều bước sẽ được bổ sung sau.
- Cần kiểm thử trên máy Windows sạch trước khi phát hành rộng rãi.
