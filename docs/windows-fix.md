# Windows 桌面端切窗修复 V4.1

[LWD666 的原项目](https://github.com/LWD666/astral-companion) · [Trusher 的发布页](https://github.com/Trusher/astral-companion/releases/tag/windows-fix-v4.1) · [提交给原作者的 PR #1](https://github.com/LWD666/astral-companion/pull/1)

原版 Windows 播放器来自 [v2.2.0-rc.1](https://github.com/LWD666/astral-companion/releases/tag/v2.2.0-rc.1)。Fork 保留上游 v2.3.0 的 DSH 适配器，没有修改 DSH。V4.1 仅是社区修复编号，播放器文件的产品版本为 `2.2.0-rc.1+trusher.4.1`。

## 什么情况下会出现问题

在 2560 × 1380 可用区域、系统缩放 125% 的环境中，打开两个进程名为 `ChatGPT.exe` 的桌面端窗口。在新对话的居中输入框、已有对话的底部输入框以及带工具栏的页面间切换。

旧版要求输入框宽度超过窗口的 21%。居中输入框的可编辑部分只有 426 像素，低于约 538 像素的门槛。过渡时还可能短暂出现两个输入框。测量失败会中断显示，工具栏也会改变右侧可用宽度，导致角色随页面缩放。

## 具体改动

| 文件 | 行为变化 |
| --- | --- |
| `src/windows/Geometry.cs` | 结合分组和两侧按钮识别紧凑输入框。区分右侧工具区和正文。按窗口、边界、测量代次过滤过期结果，至多保留两个并发测量任务。 |
| `src/windows/Native.cs` | 监听前台窗口变化，辨识 Windows 桌面。根据窗口可用尺寸、显示缩放、停靠空间及用户设置计算画布。 |
| `src/windows/Program.cs` | 切换时立即调整层级，保留定时检查。等待测量时用临时保护区。托盘显示锁定状态。重复定位失败时保持待机，重新定位成功后才标记为激活。 |
| `web/ambient.js` | 复用背景遮罩，输入框、菜单和工具区只改变局部透明度。预加载角色遮罩并丢弃过期结果，预解码失败时交给 CSS 加载。 |
| `src/windows/Direct.cs` | 显示前先校正层级。回桌面时隐藏 WebView2 控制器和外层窗口，将其移出虚拟桌面。重新激活聊天窗口后恢复。 |

回桌面右键受阻出现在开发中的中间版本。只隐藏外层窗体时，WebView2 的输入窗口仍可能可见。同步隐藏后已在实机确认桌面右键菜单恢复。V4.1 在本地 V4 基础上又补充了连续定位失败和遮罩预解码失败的处理。

## 验证范围

- Windows x64、WebView2 158.0.4370.61。独立欣赏窗和 GPU 陪伴层自检均通过。
- 在屏幕外模拟两个窗口。角色大小 100% 和 150% 各切换 20 次，分别采样 763 和 752 帧。未检测到角色尺寸、位置、可见性或背景遮罩异常。覆盖等待新测量、迟到结果、工具栏、弹窗、隐藏和恢复。
- 模拟遮罩预加载失败、连续两次无法定位，核验遮罩回退、待机状态及再次恢复。自检检查窗口与 WebView 状态，未逐帧录制真实桌面。显卡、显示器布局和客户端版本会影响实际表现。
- 在线与离线各在空目录生成并校验 22 个文件。原包 21 个文件中 19 个保持原样，替换主程序和 `web/ambient.js`，另加一份修复说明。选错 ZIP、保持长度但修改一个字节、重复写入已有结果目录均被拒绝。

窗口被最小化、太小、启用高对比度或回到桌面时，陪伴层会主动隐藏。跨不同 DPI、窗口大小或停靠模式时仍会重新适配。若只跟随某一个窗口，先检查托盘中的锁定选项。

## 构建和复验

Windows x64 需要 .NET Framework 4.8、WebView2 Runtime 和 WebGL 2。编译另需 Python 3.10 或更新版本。克隆本 Fork，在仓库根目录执行以下命令。最后一项参数指向下载的原版 Windows ZIP。

```powershell
python -B run.py --build-only
python -B tools/windows-fix/build.py .\AstralCompanion-Firefly-v2.2.0-rc.1-win-x64.zip
```

如已解压原版，可为第一条命令附加 `--sdk-dir` 和原版 EXE 所在目录进行离线构建。修复包和 `SHA256SUMS.txt` 输出到 `build/windows-fix`。本机构建的编译时间戳等可能不同，请用发布页的摘要校验从 GitHub 下载的文件。

在新目录解压修复包，运行 `ApplyFix.exe`。也可以通过 `--offline <原版 ZIP 路径>` 或 `--download` 在无交互模式下生成，成功返回 0。程序不会启动下载内容。进入生成的文件夹后，逐次运行以下命令并核对每次的自检结果。

```powershell
Start-Process .\AstralCompanion.exe -ArgumentList '--selftest' -Wait
Get-Content .\proof\native.txt -Tail 1
Start-Process .\AstralCompanion.exe -ArgumentList '--selftest --follow' -Wait
Get-Content .\proof\native.txt -Tail 1
```

预期分别为 `PASS studio` 和 `PASS GPU overlay`。两次运行使用单独的测试配置，不接管真实聊天窗口。

## 来源与许可

感谢 LWD666 开源播放器。保留 [MIT 代码许可](../LICENSE) 和 [原资源条款](../ASSETS.md)。公开补丁在构建时剔除 EXE 中的同人图标区段，安装时从校验通过的原版 EXE 复制该区段。皮肤与 WebView2 组件均沿用原包。流萤角色版权归米哈游所有，相关素材仅供个人免费、非商业体验，严禁商用与倒卖。
