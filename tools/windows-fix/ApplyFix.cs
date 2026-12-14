// Trusher community patch for LWD666/astral-companion. MIT for code only.
using System;
using System.IO;
using System.IO.Compression;
using System.Net;
using System.Reflection;
using System.Security.Cryptography;
using System.Threading.Tasks;
using System.Windows.Forms;

[assembly: AssemblyTitle("星轨伴行 · Windows 社区修复工具")]
[assembly: AssemblyCompany("Trusher")]
[assembly: AssemblyVersion(Data.Version + ".0.0")]
[assembly: AssemblyInformationalVersion("windows-fix-v" + Data.Version)]

internal static class ApplyFix {
    const string Title = "星轨伴行 · Windows 社区修复 V" + Data.Version;
    const string FolderName = "AstralCompanion-V" + Data.Version;
    const string Original = "AstralCompanion-Firefly-v2.2.0-rc.1-win-x64.zip";
    const string Url = "https://github.com/LWD666/astral-companion/releases/download/v2.2.0-rc.1/" + Original;
    static readonly string Root = AppDomain.CurrentDomain.BaseDirectory;
    static readonly string Output = Path.Combine(Root, FolderName);

    static void Verify(byte[] data, string expected, string name) {
        using (var sha = SHA256.Create()) {
            string hex = BitConverter.ToString(sha.ComputeHash(data)).Replace("-", "").ToLowerInvariant();
            if (hex != expected)
                throw new InvalidDataException(name + " 的 SHA-256 不匹配，已停止。请使用 LWD666 发布的原版 Windows ZIP。");
        }
    }

    static void Append(Stream output, string part) {
        using (var stream = Assembly.GetExecutingAssembly().GetManifestResourceStream(part))
            stream.CopyTo(output);
    }

    static byte[] Download() {
        ServicePointManager.SecurityProtocol = SecurityProtocolType.Tls12;
        var request = WebRequest.CreateHttp(Url);
        request.Timeout = request.ReadWriteTimeout = 60000;
        request.UserAgent = "Trusher-AstralCompanion-Windows-Fix/" + Data.Version;
        using (var response = request.GetResponse())
        using (var stream = response.GetResponseStream())
        using (var data = new MemoryStream()) {
            byte[] buf = new byte[65536];
            int n;
            while ((n = stream.Read(buf, 0, buf.Length)) > 0) {
                if (data.Length + n > 7965174) throw new InvalidDataException("原版文件大小异常。");
                data.Write(buf, 0, n);
            }
            return data.ToArray();
        }
    }

    static void Assemble(string zip) {
        if (Directory.Exists(Output) || File.Exists(Output))
            throw new IOException("已存在 " + FolderName + "。请在新的空目录解压修复包，原目录不会被覆盖。");
        if (zip != null && new FileInfo(zip).Length != 7965174)
            throw new InvalidDataException("请选择未经修改的 " + Original);
        byte[] data = zip == null ? Download() : File.ReadAllBytes(zip);
        Verify(data, Data.Original, Original);

        // Only the exact upstream ZIP is extracted. Move the new folder into place last.
        var stage = Directory.CreateDirectory(Path.Combine(Root, "work-" + Guid.NewGuid().ToString("N")));
        try {
            using (var archive = new ZipArchive(new MemoryStream(data), ZipArchiveMode.Read))
                archive.ExtractToDirectory(stage.FullName);
            string folder = Path.Combine(stage.FullName, "星轨伴行");
            string exe = Path.Combine(folder, "AstralCompanion.exe");
            byte[] original = File.ReadAllBytes(exe);
            using (var player = new MemoryStream()) {
                Append(player, "before");
                player.Write(original, Data.Offset, Data.Count);
                Append(player, "after");
                byte[] result = player.ToArray();
                Verify(result, Data.Exe, "AstralCompanion.exe");
                File.WriteAllBytes(exe, result);
            }
            using (var script = new MemoryStream()) {
                Append(script, "script");
                byte[] result = script.ToArray();
                Verify(result, Data.JS, "ambient.js");
                File.WriteAllBytes(Path.Combine(folder, "web", "ambient.js"), result);
            }
            using (var notes = File.Create(Path.Combine(folder, "V" + Data.Version + "-修复说明.txt"))) Append(notes, "notes");
            Directory.Move(folder, Output);
        } finally {
            stage.Delete(true);
        }
    }

    [STAThread]
    static int Main(string[] args) {
        // Non-interactive checks use a fresh directory and never launch the player.
        if (args.Length > 0) {
            try {
                if (args.Length == 1 && args[0] == "--download") Assemble(null);
                else if (args.Length == 2 && args[0] == "--offline") Assemble(args[1]);
                else return 2;
                return 0;
            } catch (Exception e) {
                Console.Error.WriteLine(e.Message);
                return 1;
            }
        }
        Application.EnableVisualStyles();
        string zip = Path.Combine(Root, Original);
        if (!File.Exists(zip)) {
            var answer = MessageBox.Show(
                "原作 LWD666  ·  社区修复 Trusher\r\n仅供个人免费、非商业体验。不会覆盖旧版。\r\n\r\n" +
                "是否从原作者的 GitHub 下载 v2.2.0-rc.1 原包（约 8 MB）？\r\n" +
                "选“否”可选择电脑上已有的原版 ZIP。",
                Title, MessageBoxButtons.YesNoCancel);
            if (answer == DialogResult.Cancel) return 0;
            if (answer == DialogResult.Yes) zip = null;
            else using (var dialog = new OpenFileDialog { Title = Original, Filter = "Windows ZIP|*.zip" }) {
                if (dialog.ShowDialog() != DialogResult.OK) return 0;
                zip = dialog.FileName;
            }
        }
        int status = 0;
        using (var progress = new Form { Width = 460, Height = 120, Text = Title, ControlBox = false,
                                         StartPosition = FormStartPosition.CenterScreen, FormBorderStyle = FormBorderStyle.FixedDialog }) {
            progress.Controls.Add(new Label { AutoSize = true, Left = 20, Top = 26,
                Text = zip == null ? "正在下载并校验原版，随后生成修复版…" : "正在校验原版并生成修复版…" });
            progress.Shown += async delegate {
                try {
                    await Task.Run(() => Assemble(zip));
                    MessageBox.Show(progress, "修复版已生成并通过校验。\r\n\r\n" + Output +
                        "\r\n\r\n请从托盘退出旧版并关闭欣赏窗，再打开新文件夹里的 AstralCompanion.exe。", Title);
                } catch (Exception e) {
                    status = 1;
                    MessageBox.Show(progress, e.Message +
                        "\r\n\r\n若下载失败，请按使用说明手动下载原版 ZIP，再离线运行。", Title);
                }
                progress.Close();
            };
            Application.Run(progress);
        }
        return status;
    }
}
