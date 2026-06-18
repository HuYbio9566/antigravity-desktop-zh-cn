<div align="center">

# Antigravity Desktop 简体中文补丁

让独立版 Google Antigravity 主应用拥有更完整的简体中文界面。

[![Release](https://img.shields.io/github/v/release/HuYbio9566/antigravity-desktop-zh-cn?display_name=tag)](https://github.com/HuYbio9566/antigravity-desktop-zh-cn/releases)
[![macOS](https://img.shields.io/badge/macOS-12%2B-black?logo=apple)](#兼容性)
[![License](https://img.shields.io/github/license/HuYbio9566/antigravity-desktop-zh-cn)](LICENSE)
[![Validate](https://github.com/HuYbio9566/antigravity-desktop-zh-cn/actions/workflows/validate.yml/badge.svg)](https://github.com/HuYbio9566/antigravity-desktop-zh-cn/actions/workflows/validate.yml)

[下载安装](#安装) · [恢复原版](#恢复原版) · [常见问题](#常见问题) · [提交反馈](https://github.com/HuYbio9566/antigravity-desktop-zh-cn/issues)

</div>

> [!IMPORTANT]
> 本项目适用于独立的 **Antigravity.app**，不是 **Antigravity IDE.app**。两者已经是不同的客户端，旧版 IDE 汉化方法不适用于这里。

## 界面预览

![Antigravity 中文主页](docs/images/home.png)

![Antigravity 中文权限设置](docs/images/settings-permissions.png)

## 功能

- 汉化主页、设置、对话、项目、权限、浏览器、模型等常用界面。
- 汉化 macOS 原生菜单、加载页、托盘和退出确认。
- 首轮翻译完成前隐藏动态页面，避免启动时闪现英文。
- 不修改账号、模型选择、请求内容或 `language_server` 二进制。
- 安装前完整备份原版应用，支持一键恢复。
- 新版本结构不兼容时停止安装，避免盲目覆盖应用。
- 翻译表独立存放，方便社区补充和校对。

## 兼容性

| 项目 | 状态 |
| --- | --- |
| macOS 12 及以上 | 支持 |
| Apple Silicon | 已测试 |
| Antigravity 2.1.4 | 已测试 |
| Antigravity 后续版本 | 安装器会检查关键结构，建议先查看 Releases |
| Antigravity IDE | 不适用 |
| Windows / Linux | 暂未支持 |

## 安装

### 方法一：下载 Release（推荐）

1. 打开 [Releases](https://github.com/HuYbio9566/antigravity-desktop-zh-cn/releases/latest)。
2. 下载 `antigravity-desktop-zh-cn-v*.zip` 并解压。
3. 退出 Antigravity。
4. 双击 `install-mac.command`。
5. 选择 `1`，输入 Mac 登录密码并按回车。

输入密码时终端不会显示字符，这是 macOS 的正常行为。

### 方法二：克隆仓库

```bash
git clone https://github.com/HuYbio9566/antigravity-desktop-zh-cn.git
cd antigravity-desktop-zh-cn
./install-mac.command
```

安装时，原版应用会备份为：

```text
/Applications/Antigravity.backup-before-zh-CN-时间.app
```

## 恢复原版

再次双击 `install-mac.command`，选择 `2`。安装器会：

1. 退出 Antigravity；
2. 删除已打补丁的应用；
3. 将备份恢复为 `/Applications/Antigravity.app`；
4. 重新启动原版 Antigravity。

如果 Antigravity 已自动更新，建议先恢复原版，再使用最新 Release 重新安装补丁。

从本项目旧版本升级时，直接运行新版安装器即可。安装器会自动从原版备份重建补丁。

## 工作原理

Antigravity 主应用由 Electron 外壳和本地 `language_server` 动态前端组成。界面虽然以 `zh-CN` 的 Chromium 区域启动，但应用文本没有官方中文资源。

本项目会：

1. 复制 Antigravity 到临时目录；
2. 在 Electron `preload.js` 中加入仅作用于显示层的翻译模块；
3. 翻译文本节点、占位符、标题和无障碍标签；
4. 汉化 Electron 外壳与 macOS 原生菜单；
5. 更新 Electron ASAR 完整性信息；
6. 保留应用原有权限并进行本机 ad-hoc 重签名；
7. 验证补丁和签名后，备份并替换原应用。

补丁不读取或上传对话、账号、Cookie、文件内容及密钥。脚本本身也不会发起网络请求。

## 已知限制

- 这是非官方显示层翻译。服务端新下发的文本可能暂时仍为英文。
- 专有名词、模型名、文件名、代码、终端内容和用户输入不会翻译。
- Antigravity 更新可能覆盖补丁，需要重新安装。
- 修改应用后，Google 的原始 Developer ID 签名会变为本机 ad-hoc 签名；恢复原版即可恢复官方签名。
- 翻译层定期扫描新增界面节点，极低配置设备上可能产生轻微额外开销。

## 常见问题

### 双击脚本没有反应

在终端中运行：

```bash
chmod +x install-mac.command
./install-mac.command
```

### 安装后仍有英文

请先完全退出再重新打开 Antigravity。若仍有遗漏，请通过 [翻译遗漏 Issue](https://github.com/HuYbio9566/antigravity-desktop-zh-cn/issues/new?template=translation.yml) 提交英文原文和截图。

### 新版本提示结构不兼容

这是保护机制。请不要手工强制覆盖，在 Issues 中提交 Antigravity 版本号，等待项目更新。

### 会影响 Antigravity IDE 吗？

不会。本项目只处理 `/Applications/Antigravity.app`，不会修改 `Antigravity IDE.app`。

## 参与贡献

欢迎补充翻译、适配新版本、改进安装器或撰写文档。请先阅读 [CONTRIBUTING.md](CONTRIBUTING.md)。

翻译位于：

```text
resources/zh-CN.json
```

## 安全与隐私

发现安全问题时，请不要创建公开 Issue。请按照 [SECURITY.md](SECURITY.md) 中的方式私下报告。

## 免责声明

本项目是社区维护的非官方项目，与 Google 或 Antigravity 团队无隶属或合作关系。Antigravity、Google 及相关商标归其权利人所有。使用前请自行评估风险，并遵守相关服务条款。

## License

[MIT](LICENSE)
