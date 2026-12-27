using System;
using System.IO;
using System.IO.Compression;
using System.Reflection;
using System.Collections.Generic;
using System.Diagnostics;
using System.Drawing;
using System.Text;
using System.Windows.Forms;
using Microsoft.Win32;

internal sealed class SetupConfig
{
    public string AppName = "Application";
    public string Version = "1.0.0";
    public string Publisher = "";
    public string Description = "";
    public string AppExe = "";
    public string InstallDir = "";
    public bool DesktopShortcut = true;
    public bool StartMenuShortcut = true;
    public bool RunAfterInstall = true;
    public bool AllowChangeDir = true;
    public bool RequireAdmin = false;
    public bool EnableSilent = true;
    public string ThemeColor = "#167C4A";
    public bool ShowLicense = false;
    public string LicenseText = "";

    public static SetupConfig Load()
    {
        SetupConfig c = new SetupConfig();
        Assembly a = Assembly.GetExecutingAssembly();
        using (Stream s = a.GetManifestResourceStream("SetupConfig.txt"))
        {
            if (s == null) throw new Exception("Missing installer configuration.");
            using (StreamReader r = new StreamReader(s, Encoding.ASCII))
            {
                string line;
                while ((line = r.ReadLine()) != null)
                {
                    int p = line.IndexOf('=');
                    if (p < 1) continue;
                    string key = line.Substring(0, p);
                    string value = Encoding.UTF8.GetString(Convert.FromBase64String(line.Substring(p + 1)));
                    switch (key)
                    {
                        case "app_name": c.AppName = value; break;
                        case "version": c.Version = value; break;
                        case "publisher": c.Publisher = value; break;
                        case "description": c.Description = value; break;
                        case "app_exe": c.AppExe = value; break;
                        case "install_dir": c.InstallDir = value; break;
                        case "desktop_shortcut": c.DesktopShortcut = value == "1"; break;
                        case "start_menu_shortcut": c.StartMenuShortcut = value == "1"; break;
                        case "run_after_install": c.RunAfterInstall = value == "1"; break;
                        case "allow_change_dir": c.AllowChangeDir = value == "1"; break;
                        case "require_admin": c.RequireAdmin = value == "1"; break;
                        case "enable_silent": c.EnableSilent = value == "1"; break;
                        case "theme_color": c.ThemeColor = value; break;
                        case "show_license": c.ShowLicense = value == "1"; break;
                        case "license_text": c.LicenseText = value; break;
                    }
                }
            }
        }
        return c;
    }
}

internal sealed class InstallerForm : Form
{
    private readonly SetupConfig config;
    private TextBox destination;
    private CheckBox desktop;
    private CheckBox startMenu;
    private ProgressBar progress;
    private Label status;
    private Button install;
    private Button browse;
    private CheckBox acceptLicense;
    private string shortcutWarnings = "";

    public InstallerForm(SetupConfig c)
    {
        config = c;
        Text = "Cài đặt " + c.AppName;
        int bannerOffset = HasResource("WelcomeImage") ? 70 : 0;
        Width = 660;
        Height = (c.ShowLicense ? 610 : 450) + bannerOffset;
        MinimumSize = new Size(660, (c.ShowLicense ? 610 : 450) + bannerOffset);
        StartPosition = FormStartPosition.CenterScreen;
        Font = new Font("Segoe UI", 9F);
        BackColor = Color.White;
        try { Icon = Icon.ExtractAssociatedIcon(Application.ExecutablePath); } catch { }

        Label title = new Label();
        title.Text = c.AppName;
        title.Font = new Font("Segoe UI", 20F, FontStyle.Bold);
        title.ForeColor = Color.FromArgb(28, 43, 65);
        title.SetBounds(HasResource("LogoImage") ? 110 : 28, 22, 500, 42);
        Controls.Add(title);
        AddImageResource("LogoImage", 30, 20, 64, 64, PictureBoxSizeMode.Zoom);
        if (bannerOffset > 0)
            AddImageResource("WelcomeImage", 30, 145, 580, 55, PictureBoxSizeMode.Zoom);

        Label version = new Label();
        version.Text = "Phiên bản " + c.Version + (String.IsNullOrEmpty(c.Publisher) ? "" : "  •  " + c.Publisher);
        version.SetBounds(HasResource("LogoImage") ? 112 : 30, 68, 500, 24);
        Controls.Add(version);

        Label desc = new Label();
        desc.Text = c.Description;
        desc.SetBounds(30, 98, 550, 42);
        Controls.Add(desc);

        Label folder = new Label();
        folder.Text = "Thư mục cài đặt";
        folder.SetBounds(30, 155 + bannerOffset, 540, 22);
        Controls.Add(folder);

        destination = new TextBox();
        destination.SetBounds(30, 180 + bannerOffset, 450, 28);
        destination.Text = DefaultFolder();
        Controls.Add(destination);

        browse = new Button();
        browse.Text = "Duyệt...";
        browse.SetBounds(490, 178 + bannerOffset, 88, 30);
        browse.Enabled = c.AllowChangeDir;
        browse.Click += BrowseFolder;
        Controls.Add(browse);

        desktop = new CheckBox();
        desktop.Text = "Tạo biểu tượng ngoài Desktop";
        desktop.Checked = c.DesktopShortcut;
        desktop.SetBounds(30, 225 + bannerOffset, 250, 25);
        Controls.Add(desktop);

        startMenu = new CheckBox();
        startMenu.Text = "Tạo lối tắt trong Start Menu";
        startMenu.Checked = c.StartMenuShortcut;
        startMenu.SetBounds(30, 253 + bannerOffset, 280, 25);
        Controls.Add(startMenu);

        progress = new ProgressBar();
        progress.SetBounds(30, 292 + bannerOffset, 548, 18);
        progress.Visible = false;
        Controls.Add(progress);

        status = new Label();
        status.Text = "Sẵn sàng cài đặt.";
        status.SetBounds(30, 315 + bannerOffset, 420, 22);
        Controls.Add(status);

        install = new Button();
        install.Text = "Cài đặt";
        install.BackColor = ParseThemeColor(c.ThemeColor);
        install.ForeColor = Color.White;
        install.FlatStyle = FlatStyle.Flat;
        install.SetBounds(405, (c.ShowLicense ? 545 : 385) + bannerOffset, 105, 34);
        install.Click += InstallClick;
        Controls.Add(install);

        Button cancel = new Button();
        cancel.Text = "Thoát";
        cancel.SetBounds(520, (c.ShowLicense ? 545 : 385) + bannerOffset, 92, 34);
        cancel.Click += delegate { Close(); };
        Controls.Add(cancel);

        if (c.ShowLicense)
        {
            acceptLicense = new CheckBox();
            acceptLicense.Text = "Tôi đã đọc và đồng ý với điều khoản sử dụng";
            acceptLicense.SetBounds(30, 345 + bannerOffset, 580, 25);
            Controls.Add(acceptLicense);
            Label licenseLabel = new Label();
            licenseLabel.Text = "Điều khoản sử dụng:";
            licenseLabel.SetBounds(30, 375 + bannerOffset, 580, 22);
            Controls.Add(licenseLabel);
            TextBox licenseText = new TextBox();
            licenseText.Multiline = true;
            licenseText.ReadOnly = true;
            licenseText.ScrollBars = ScrollBars.Vertical;
            licenseText.BackColor = Color.FromArgb(248, 250, 252);
            licenseText.Text = c.LicenseText;
            licenseText.SetBounds(30, 400 + bannerOffset, 580, 125);
            Controls.Add(licenseText);
            acceptLicense.CheckedChanged += delegate { install.Enabled = acceptLicense.Checked; };
            install.Enabled = false;
        }
    }

    private static bool HasResource(string name)
    {
        return Assembly.GetExecutingAssembly().GetManifestResourceInfo(name) != null;
    }

    private void AddImageResource(string name, int x, int y, int width, int height, PictureBoxSizeMode mode)
    {
        try
        {
            using (Stream stream = Assembly.GetExecutingAssembly().GetManifestResourceStream(name))
            {
                if (stream == null) return;
                PictureBox box = new PictureBox();
                using (MemoryStream copy = new MemoryStream())
                {
                    stream.CopyTo(copy);
                    copy.Position = 0;
                    box.Image = Image.FromStream(copy);
                    box.Image = new Bitmap(box.Image);
                }
                box.SizeMode = mode;
                box.SetBounds(x, y, width, height);
                Controls.Add(box);
            }
        }
        catch { }
    }

    private static Color ParseThemeColor(string value)
    {
        try { return ColorTranslator.FromHtml(value); }
        catch { return Color.FromArgb(22, 124, 74); }
    }

    private string DefaultFolder()
    {
        string basePath;
        if (config.RequireAdmin)
            basePath = Environment.GetFolderPath(Environment.SpecialFolder.ProgramFiles);
        else
            basePath = Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData), "Programs");
        string configured = config.InstallDir ?? "";
        configured = configured.Replace("{autopf}", Environment.GetFolderPath(Environment.SpecialFolder.ProgramFiles));
        configured = configured.Replace("{localappdata}", Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData));
        configured = configured.Replace("{#MyAppName}", config.AppName);
        if (!String.IsNullOrWhiteSpace(configured) && !configured.Contains("{app}"))
            return Path.GetFullPath(configured);
        return Path.Combine(basePath, config.AppName);
    }

    private void BrowseFolder(object sender, EventArgs e)
    {
        using (FolderBrowserDialog d = new FolderBrowserDialog())
        {
            d.SelectedPath = destination.Text;
            d.Description = "Chọn thư mục cài đặt";
            if (d.ShowDialog(this) == DialogResult.OK) destination.Text = d.SelectedPath;
        }
    }

    private void InstallClick(object sender, EventArgs e)
    {
        if (String.IsNullOrWhiteSpace(destination.Text))
        {
            MessageBox.Show(this, "Vui lòng chọn thư mục cài đặt.", "Thiếu thông tin", MessageBoxButtons.OK, MessageBoxIcon.Warning);
            return;
        }
        string dest = Path.GetFullPath(destination.Text.Trim());
        if (Directory.Exists(dest) && Directory.GetFileSystemEntries(dest).Length > 0)
        {
            if (MessageBox.Show(this, "Thư mục đích không trống. Tiếp tục cài đặt?", "Xác nhận", MessageBoxButtons.YesNo, MessageBoxIcon.Question) != DialogResult.Yes)
                return;
        }

        if (config.ShowLicense && (acceptLicense == null || !acceptLicense.Checked))
        {
            MessageBox.Show(this, "Bạn cần đồng ý với điều khoản trước khi cài đặt.", "Điều khoản", MessageBoxButtons.OK, MessageBoxIcon.Warning);
            return;
        }
        install.Enabled = false;
        browse.Enabled = false;
        progress.Visible = true;
        string currentStage = "Chuẩn bị thư mục cài đặt";
        try
        {
            Directory.CreateDirectory(dest);
            currentStage = "Giải nén dữ liệu";
            using (Stream s = Assembly.GetExecutingAssembly().GetManifestResourceStream("Payload.zip"))
            using (ZipArchive zip = new ZipArchive(s, ZipArchiveMode.Read))
            {
                List<ZipArchiveEntry> entries = new List<ZipArchiveEntry>();
                foreach (ZipArchiveEntry entry in zip.Entries)
                    if (!String.IsNullOrEmpty(entry.Name)) entries.Add(entry);
                progress.Minimum = 0;
                progress.Maximum = Math.Max(1, entries.Count);
                int index = 0;
                foreach (ZipArchiveEntry entry in entries)
                {
                    string target = Path.GetFullPath(Path.Combine(dest, entry.FullName.Replace('/', Path.DirectorySeparatorChar)));
                    string root = dest.TrimEnd(Path.DirectorySeparatorChar) + Path.DirectorySeparatorChar;
                    if (!target.StartsWith(root, StringComparison.OrdinalIgnoreCase))
                        throw new Exception("Gói cài đặt chứa đường dẫn không an toàn.");
                    Directory.CreateDirectory(Path.GetDirectoryName(target));
                    entry.ExtractToFile(target, true);
                    index++;
                    progress.Value = index;
                    status.Text = "Đang cài: " + entry.Name;
                    Application.DoEvents();
                }
            }

            currentStage = "Tạo trình gỡ cài đặt";
            string uninstaller = Path.Combine(dest, "uninstall.exe");
            File.Copy(Application.ExecutablePath, uninstaller, true);

            string appTarget = String.IsNullOrWhiteSpace(config.AppExe) ? null : Path.Combine(dest, config.AppExe);
            string appIcon = Path.Combine(dest, "_smartsetup_app.ico");
            if (!File.Exists(appIcon)) appIcon = Application.ExecutablePath;

            currentStage = "Tạo shortcut";
            if (!String.IsNullOrEmpty(appTarget) && File.Exists(appTarget))
            {
                if (desktop.Checked)
                {
                    try { CreateShortcut(Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.DesktopDirectory), config.AppName + ".lnk"), appTarget, dest, appIcon, ""); }
                    catch (Exception shortcutEx) { shortcutWarnings += "Desktop: " + shortcutEx.Message + Environment.NewLine; }
                }
                if (startMenu.Checked)
                {
                    try { CreateShortcut(Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.StartMenu), "Programs", config.AppName, config.AppName + ".lnk"), appTarget, dest, appIcon, ""); }
                    catch (Exception shortcutEx) { shortcutWarnings += "Start Menu: " + shortcutEx.Message + Environment.NewLine; }
                }
            }
            // Uninstaller remains available through Windows Apps & Features; skip a fragile extra Start Menu link.

            currentStage = "Đăng ký gỡ cài đặt trong Windows";
            RegisterUninstall(dest, uninstaller);
            status.Text = "Cài đặt hoàn tất.";
            progress.Value = progress.Maximum;
            string successMessage = "Đã cài đặt " + config.AppName + " tại:\n" + dest;
            if (!String.IsNullOrEmpty(shortcutWarnings))
                successMessage += "\n\nMột số shortcut không tạo được:\n" + shortcutWarnings;
            MessageBox.Show(this, successMessage, "Hoàn tất", MessageBoxButtons.OK, MessageBoxIcon.Information);

            currentStage = "Khởi chạy ứng dụng";
            if (config.RunAfterInstall && !String.IsNullOrWhiteSpace(config.AppExe))
            {
                string exe = Path.Combine(dest, config.AppExe);
                if (File.Exists(exe)) Process.Start(new ProcessStartInfo(exe) { WorkingDirectory = dest });
            }
            Close();
        }
        catch (Exception ex)
        {
            install.Enabled = true;
            browse.Enabled = config.AllowChangeDir;
            MessageBox.Show(this, "Cài đặt thất bại tại bước: " + currentStage + "\n\n" + ex.ToString(), "Lỗi", MessageBoxButtons.OK, MessageBoxIcon.Error);
        }
    }

    private static void CreateShortcut(string link, string target, string working, string icon, string args)
    {
        Directory.CreateDirectory(Path.GetDirectoryName(link));
        string script =
            "$ErrorActionPreference='Stop';" +
            "$shell=New-Object -ComObject WScript.Shell;" +
            "$shortcut=$shell.CreateShortcut(" + PsLiteral(link) + ");" +
            "$shortcut.TargetPath=" + PsLiteral(target) + ";" +
            "$shortcut.WorkingDirectory=" + PsLiteral(working) + ";" +
            "$shortcut.Arguments=" + PsLiteral(args) + ";" +
            "$shortcut.IconLocation=" + PsLiteral(icon) + ";" +
            "$shortcut.Save();";
        string encoded = Convert.ToBase64String(Encoding.Unicode.GetBytes(script));
        ProcessStartInfo psi = new ProcessStartInfo("powershell.exe", "-NoProfile -NonInteractive -ExecutionPolicy Bypass -EncodedCommand " + encoded);
        psi.UseShellExecute = false;
        psi.CreateNoWindow = true;
        psi.RedirectStandardOutput = true;
        psi.RedirectStandardError = true;
        using (Process p = Process.Start(psi))
        {
            string stdout = p.StandardOutput.ReadToEnd();
            string stderr = p.StandardError.ReadToEnd();
            p.WaitForExit();
            if (p.ExitCode != 0)
                throw new Exception("Không tạo được shortcut: " + link + Environment.NewLine + stderr + stdout);
        }
    }

    private static string PsLiteral(string value)
    {
        return "'" + (value ?? "").Replace("'", "''") + "'";
    }

    private void RegisterUninstall(string dest, string uninstaller)
    {
        string keyName = @"Software\Microsoft\Windows\CurrentVersion\Uninstall\SmartSetup_" + config.AppName;
        using (RegistryKey key = Registry.CurrentUser.CreateSubKey(keyName))
        {
            key.SetValue("DisplayName", config.AppName);
            key.SetValue("DisplayVersion", config.Version);
            key.SetValue("Publisher", config.Publisher);
            key.SetValue("InstallLocation", dest);
            key.SetValue("UninstallString", "\"" + uninstaller + "\" --uninstall");
            key.SetValue("DisplayIcon", uninstaller);
        }
    }
}

internal static class Program
{
    // Program owns the silent installer path, so it needs its own shortcut helper.
    private static void CreateShortcut(string link, string target, string working, string icon, string args)
    {
        Directory.CreateDirectory(Path.GetDirectoryName(link));
        string script =
            "$ErrorActionPreference='Stop';" +
            "$shell=New-Object -ComObject WScript.Shell;" +
            "$shortcut=$shell.CreateShortcut(" + PsLiteral(link) + ");" +
            "$shortcut.TargetPath=" + PsLiteral(target) + ";" +
            "$shortcut.WorkingDirectory=" + PsLiteral(working) + ";" +
            "$shortcut.Arguments=" + PsLiteral(args) + ";" +
            "$shortcut.IconLocation=" + PsLiteral(icon) + ";" +
            "$shortcut.Save();";
        string encoded = Convert.ToBase64String(Encoding.Unicode.GetBytes(script));
        ProcessStartInfo psi = new ProcessStartInfo("powershell.exe", "-NoProfile -NonInteractive -ExecutionPolicy Bypass -EncodedCommand " + encoded);
        psi.UseShellExecute = false;
        psi.CreateNoWindow = true;
        psi.RedirectStandardOutput = true;
        psi.RedirectStandardError = true;
        using (Process p = Process.Start(psi))
        {
            string stdout = p.StandardOutput.ReadToEnd();
            string stderr = p.StandardError.ReadToEnd();
            p.WaitForExit();
            if (p.ExitCode != 0)
                throw new Exception("Không tạo được shortcut: " + link + Environment.NewLine + stderr + stdout);
        }
    }

    private static string PsLiteral(string value)
    {
        return "'" + (value ?? "").Replace("'", "''") + "'";
    }

    [STAThread]
    private static void Main(string[] args)
    {
        SetupConfig config = SetupConfig.Load();
        bool silent = HasArg(args, "/S") || HasArg(args, "/silent") ||
                      HasArg(args, "--silent") || HasArg(args, "/verysilent");
        bool acceptLicense = HasArg(args, "--accept-license");

        if (HasArg(args, "--uninstall"))
        {
            if (silent) Uninstall(config);
            else if (MessageBox.Show("Bạn có chắc muốn gỡ " + config.AppName + " khỏi máy tính?", "Gỡ cài đặt", MessageBoxButtons.YesNo, MessageBoxIcon.Question) == DialogResult.Yes)
                Uninstall(config);
            return;
        }

        if (silent)
        {
            if (!config.EnableSilent)
            {
                WriteSilentLog(config, "ERROR: Silent Install chưa được bật trong cấu hình.");
                Environment.ExitCode = 2;
                return;
            }
            if (config.ShowLicense && !acceptLicense)
            {
                WriteSilentLog(config, "ERROR: Bộ cài yêu cầu điều khoản. Hãy thêm tham số --accept-license sau khi đã chấp thuận điều khoản.");
                Environment.ExitCode = 3;
                return;
            }
            if (config.RequireAdmin && !IsAdministrator())
            {
                try
                {
                    ProcessStartInfo elevated = new ProcessStartInfo(Application.ExecutablePath, BuildElevatedArguments(args));
                    elevated.Verb = "runas";
                    Process.Start(elevated);
                }
                catch (Exception ex)
                {
                    WriteSilentLog(config, "ERROR: Không thể yêu cầu quyền Administrator: " + ex);
                    Environment.ExitCode = 4;
                }
                return;
            }
            try
            {
                SilentInstall(config);
                Environment.ExitCode = 0;
            }
            catch (Exception ex)
            {
                WriteSilentLog(config, "ERROR: " + ex);
                Environment.ExitCode = 1;
            }
            return;
        }

        if (config.RequireAdmin && !IsAdministrator())
        {
            ProcessStartInfo start = new ProcessStartInfo(Application.ExecutablePath, "--install");
            start.Verb = "runas";
            try { Process.Start(start); } catch { }
            return;
        }

        Application.EnableVisualStyles();
        Application.SetCompatibleTextRenderingDefault(false);
        Application.Run(new InstallerForm(config));
    }

    private static bool HasArg(string[] args, string value)
    {
        foreach (string arg in args)
            if (String.Equals(arg, value, StringComparison.OrdinalIgnoreCase)) return true;
        return false;
    }

    private static string BuildElevatedArguments(string[] args)
    {
        return String.Join(" ", args);
    }

    private static void WriteSilentLog(SetupConfig config, string message)
    {
        try
        {
            string log = Path.Combine(Path.GetTempPath(), "SmartSetup_" + RegexSafe(config.AppName) + "_silent.log");
            File.AppendAllText(log, DateTime.Now.ToString("yyyy-MM-dd HH:mm:ss") + " " + message + Environment.NewLine, Encoding.UTF8);
        }
        catch { }
    }

    private static string RegexSafe(string value)
    {
        StringBuilder result = new StringBuilder();
        foreach (char ch in value ?? "Application")
            result.Append(Char.IsLetterOrDigit(ch) || ch == '-' || ch == '_' ? ch : '_');
        return result.ToString();
    }

    private static void SilentInstall(SetupConfig config)
    {
        string dest = Path.GetFullPath(new InstallerPathHelper(config).DefaultFolder);
        WriteSilentLog(config, "Starting silent install to: " + dest);
        Directory.CreateDirectory(dest);
        using (Stream stream = Assembly.GetExecutingAssembly().GetManifestResourceStream("Payload.zip"))
        {
            if (stream == null) throw new Exception("Không tìm thấy dữ liệu cài đặt Payload.zip.");
            using (ZipArchive zip = new ZipArchive(stream, ZipArchiveMode.Read))
            {
                foreach (ZipArchiveEntry entry in zip.Entries)
                {
                    if (String.IsNullOrEmpty(entry.Name)) continue;
                    string target = Path.GetFullPath(Path.Combine(dest, entry.FullName.Replace('/', Path.DirectorySeparatorChar)));
                    string root = dest.TrimEnd(Path.DirectorySeparatorChar) + Path.DirectorySeparatorChar;
                    if (!target.StartsWith(root, StringComparison.OrdinalIgnoreCase))
                        throw new Exception("Gói cài đặt chứa đường dẫn không an toàn.");
                    Directory.CreateDirectory(Path.GetDirectoryName(target));
                    entry.ExtractToFile(target, true);
                }
            }
        }

        string uninstaller = Path.Combine(dest, "uninstall.exe");
        File.Copy(Application.ExecutablePath, uninstaller, true);
        string appTarget = String.IsNullOrWhiteSpace(config.AppExe) ? null : Path.Combine(dest, config.AppExe);
        string appIcon = Path.Combine(dest, "_smartsetup_app.ico");
        if (!File.Exists(appIcon)) appIcon = Application.ExecutablePath;

        if (!String.IsNullOrEmpty(appTarget) && File.Exists(appTarget))
        {
            if (config.DesktopShortcut)
                CreateShortcut(Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.DesktopDirectory), config.AppName + ".lnk"), appTarget, dest, appIcon, "");
            if (config.StartMenuShortcut)
                CreateShortcut(Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.StartMenu), "Programs", config.AppName, config.AppName + ".lnk"), appTarget, dest, appIcon, "");
        }
        RegisterUninstallStatic(config, dest, uninstaller);
        WriteSilentLog(config, "Installation completed successfully.");

        // Silent deployments do not auto-launch the installed application.
        WriteSilentLog(config, "Silent mode: skipped automatic application launch.");
    }

    private static void RegisterUninstallStatic(SetupConfig config, string dest, string uninstaller)
    {
        string keyName = @"Software\Microsoft\Windows\CurrentVersion\Uninstall\SmartSetup_" + config.AppName;
        using (RegistryKey key = Registry.CurrentUser.CreateSubKey(keyName))
        {
            key.SetValue("DisplayName", config.AppName);
            key.SetValue("DisplayVersion", config.Version);
            key.SetValue("Publisher", config.Publisher);
            key.SetValue("InstallLocation", dest);
            key.SetValue("UninstallString", "\"" + uninstaller + "\" --uninstall");
            key.SetValue("DisplayIcon", uninstaller);
        }
    }

    private sealed class InstallerPathHelper
    {
        private readonly SetupConfig config;
        public InstallerPathHelper(SetupConfig c) { config = c; }
        public string DefaultFolder
        {
            get
            {
                string basePath = config.RequireAdmin
                    ? Environment.GetFolderPath(Environment.SpecialFolder.ProgramFiles)
                    : Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData), "Programs");
                string configured = config.InstallDir ?? "";
                configured = configured.Replace("{autopf}", Environment.GetFolderPath(Environment.SpecialFolder.ProgramFiles));
                configured = configured.Replace("{localappdata}", Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData));
                configured = configured.Replace("{#MyAppName}", config.AppName);
                if (!String.IsNullOrWhiteSpace(configured) && !configured.Contains("{app}"))
                    return Path.GetFullPath(configured);
                return Path.Combine(basePath, config.AppName);
            }
        }
    }

    private static bool IsAdministrator()
    {
        try
        {
            System.Security.Principal.WindowsIdentity id = System.Security.Principal.WindowsIdentity.GetCurrent();
            System.Security.Principal.WindowsPrincipal p = new System.Security.Principal.WindowsPrincipal(id);
            return p.IsInRole(System.Security.Principal.WindowsBuiltInRole.Administrator);
        }
        catch { return false; }
    }

    private static void Uninstall(SetupConfig config)
    {
        string installDir = Path.GetDirectoryName(Application.ExecutablePath);
        try
        {
            string desktop = Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.DesktopDirectory), config.AppName + ".lnk");
            if (File.Exists(desktop)) File.Delete(desktop);
            string menu = Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.StartMenu), "Programs", config.AppName);
            if (Directory.Exists(menu)) Directory.Delete(menu, true);
            string keyName = @"Software\Microsoft\Windows\CurrentVersion\Uninstall\SmartSetup_" + config.AppName;
            Registry.CurrentUser.DeleteSubKeyTree(keyName, false);
        }
        catch { }

        string batch = Path.Combine(Path.GetTempPath(), "smartsetup_remove_" + Guid.NewGuid().ToString("N") + ".bat");
        string exe = Application.ExecutablePath;
        string body = "@echo off\r\ntimeout /t 2 /nobreak >nul\r\ndel /f /q \"" + exe + "\"\r\nrmdir /s /q \"" + installDir + "\"\r\ndel /f /q \"%~f0\"\r\n";
        File.WriteAllText(batch, body, Encoding.Default);
        Process.Start(new ProcessStartInfo("cmd.exe", "/c \"" + batch + "\"") { WindowStyle = ProcessWindowStyle.Hidden, CreateNoWindow = true });
    }
}
