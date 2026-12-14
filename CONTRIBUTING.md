# 参与 Windows 社区修复

感谢 [LWD666](https://github.com/LWD666/astral-companion) 开源播放器。这里维护 Windows 桌面端的修复和安装工具。欢迎复现问题、改进文档或提交代码。

## 反馈问题

请在[这个 Fork 的 Pull Requests](https://github.com/Trusher/astral-companion/pulls) 先看有没有对应改动。复测上游贡献也可以在 [PR #1](https://github.com/LWD666/astral-companion/pull/1) 下补充与该修复直接相关的结果。社区安装工具的问题请留在本 Fork。

一份有用的复现记录包含这些信息。

- Windows 版本、显示器数量和缩放比例、桌面端与修复包版本
- 操作顺序，例如打开文档、收起预览、切换到文件较多的会话
- 预期结果、实际表现、复现频率和使用的“右栏显示”选项
- 可选的脱敏截图或测试结果。请遮住聊天、文件名、账号、公司信息和本机路径。

## 提交修改

1. 从本仓库 `main` 建立功能分支。一次改动解决一个问题，说明如何复现、为什么发生、怎样验证。
2. 参照[构建与复验](docs/windows-fix.md)运行对应测试。改动布局识别时，检查长短卡片、文档双向切换、新内容延迟加载及回到桌面。改动安装器时，复验在线和离线安装及原包损坏的情况。
3. 向 [Trusher/astral-companion](https://github.com/Trusher/astral-companion/compare) 提交 Pull Request，写明实测环境和未覆盖的情况。测试用虚构内容，提交前检查差异，排除本机配置、下载包、构建产物和真实会话。
4. 回馈[原项目](https://github.com/LWD666/astral-companion)时，单独整理可独立审阅的代码提交，保留原项目版本号、署名与许可。社区版的发布链接、安装工具和版本记录留在本 Fork。

## 许可范围

播放器代码按 [MIT](LICENSE) 许可提供。请保留原作者版权声明。角色、图标、皮肤、动作和其他素材遵循[原资源条款](ASSETS.md)。请勿把这些资源作为 MIT 代码重新授权或打入社区补丁。
