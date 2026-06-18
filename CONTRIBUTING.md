# 参与贡献

感谢你愿意帮助改进 Antigravity Desktop 简体中文补丁。

## 翻译贡献

界面翻译位于 `resources/zh-CN.json`，格式为：

```json
{
  "English source": "简体中文翻译"
}
```

请遵循以下原则：

- 保留产品名、模型名、协议名和代码标识符。
- 使用简洁、自然的简体中文，不逐字硬译。
- 同一术语保持一致，例如 Agent 统一译为“智能体”。
- 不加入用户信息、账号信息或截图中的私人数据。
- 修改后运行 `python3 -m json.tool resources/zh-CN.json`。

## 新版本适配

请在 Pull Request 中注明：

- Antigravity 的完整版本号；
- macOS 版本和芯片类型；
- 安装、启动、主页、设置、恢复原版是否正常；
- 原生菜单和应用签名验证结果。

不要提交 Google 的应用二进制、`app.asar`、`language_server` 或其他专有文件。

## 开发检查

```bash
python3 -m py_compile scripts/patch_antigravity_zh_cn.py
python3 -m json.tool resources/zh-CN.json >/dev/null
bash -n install-mac.command
```

安装预检需要本机已安装官方 Antigravity：

```bash
python3 scripts/patch_antigravity_zh_cn.py --dry-run
```

## Pull Request

请保持每个 PR 主题单一，并说明修改原因、验证方式和可能影响。

