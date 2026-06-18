#!/usr/bin/env python3
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import os
import plistlib
import re
import shutil
import struct
import subprocess
import tempfile
import time
from pathlib import Path
from typing import Any


APP_DEFAULT = Path("/Applications/Antigravity.app")
ROOT = Path(__file__).resolve().parent.parent
TRANSLATIONS_PATH = ROOT / "resources/zh-CN.json"
ASAR_REL = Path("Contents/Resources/app.asar")
BACKUP_GLOB = "Antigravity.backup-before-zh-CN-*.app"
MARKER = "__antigravityZhCnPatch"
PATCH_VERSION = "0.1.1"
ASAR_BLOCK_SIZE = 4 * 1024 * 1024


def run(cmd: list[str], check: bool = True) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        cmd,
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        check=check,
    )


def log(message: str) -> None:
    print(message, flush=True)


def align4(value: int) -> int:
    return value + ((4 - value % 4) % 4)


def read_asar(path: Path) -> tuple[bytes, int, dict[str, Any]]:
    data = path.read_bytes()
    if len(data) < 16 or struct.unpack_from("<I", data, 0)[0] != 4:
        raise SystemExit(f"不支持的 app.asar 格式：{path}")
    header_size = struct.unpack_from("<I", data, 4)[0]
    string_size = struct.unpack_from("<i", data, 12)[0]
    header_string = data[16 : 16 + string_size].decode("utf-8")
    header = json.loads(header_string)
    return data, header_size, header


def encode_asar_header(header: dict[str, Any]) -> tuple[bytes, str]:
    header_string = json.dumps(header, ensure_ascii=False, separators=(",", ":"))
    raw = header_string.encode("utf-8")
    payload_size = align4(4 + len(raw))
    pickle = (
        struct.pack("<I", payload_size)
        + struct.pack("<i", len(raw))
        + raw
        + b"\0" * (payload_size - 4 - len(raw))
    )
    return struct.pack("<I", 4) + struct.pack("<I", len(pickle)) + pickle, header_string


def get_entry(header: dict[str, Any], file_path: str) -> dict[str, Any]:
    node = header
    for part in file_path.split("/"):
        files = node.get("files")
        if not isinstance(files, dict) or part not in files:
            raise SystemExit(f"当前版本缺少预期文件：{file_path}")
        node = files[part]
    if "size" not in node or "offset" not in node:
        raise SystemExit(f"app.asar 文件条目不兼容：{file_path}")
    return node


def iter_file_entries(header: dict[str, Any]) -> list[dict[str, Any]]:
    result: list[dict[str, Any]] = []

    def walk(node: dict[str, Any]) -> None:
        files = node.get("files")
        if not isinstance(files, dict):
            return
        for child in files.values():
            if not isinstance(child, dict):
                continue
            if "files" in child:
                walk(child)
            elif "offset" in child and "size" in child:
                result.append(child)

    walk(header)
    return result


def integrity(data: bytes) -> dict[str, Any]:
    blocks = [
        hashlib.sha256(data[i : i + ASAR_BLOCK_SIZE]).hexdigest()
        for i in range(0, len(data), ASAR_BLOCK_SIZE)
    ]
    if not blocks:
        blocks = [hashlib.sha256(b"").hexdigest()]
    return {
        "algorithm": "SHA256",
        "hash": hashlib.sha256(data).hexdigest(),
        "blockSize": ASAR_BLOCK_SIZE,
        "blocks": blocks,
    }


def update_plist_integrity(app: Path, header_string: str) -> None:
    path = app / "Contents/Info.plist"
    with path.open("rb") as f:
        info = plistlib.load(f)
    section = info.get("ElectronAsarIntegrity", {}).get("Resources/app.asar")
    if not isinstance(section, dict) or section.get("algorithm") != "SHA256":
        raise SystemExit("Info.plist 的 ElectronAsarIntegrity 结构不兼容。")
    section["hash"] = hashlib.sha256(header_string.encode("utf-8")).hexdigest()
    tmp = path.with_suffix(".plist.tmp")
    with tmp.open("wb") as f:
        plistlib.dump(info, f, fmt=plistlib.FMT_XML)
    os.replace(tmp, path)


def replace_asar_file(app: Path, file_path: str, content: bytes) -> None:
    path = app / ASAR_REL
    data, old_header_size, header = read_asar(path)
    entry = get_entry(header, file_path)
    old_offset = int(entry["offset"])
    old_size = int(entry["size"])
    content_start = 8 + old_header_size + old_offset
    content_end = content_start + old_size
    if content_end > len(data):
        raise SystemExit(f"app.asar 文件边界异常：{file_path}")

    body = bytearray(data[8 + old_header_size :])
    body[old_offset : old_offset + old_size] = content
    delta = len(content) - old_size
    entry["size"] = len(content)
    if "integrity" in entry:
        entry["integrity"] = integrity(content)

    if delta:
        for other in iter_file_entries(header):
            if other is not entry and int(other["offset"]) > old_offset:
                value = int(other["offset"]) + delta
                other["offset"] = str(value) if isinstance(other["offset"], str) else value

    encoded, header_string = encode_asar_header(header)
    path.write_bytes(encoded + body)
    update_plist_integrity(app, header_string)


def read_asar_file(app: Path, file_path: str) -> str:
    path = app / ASAR_REL
    data, header_size, header = read_asar(path)
    entry = get_entry(header, file_path)
    start = 8 + header_size + int(entry["offset"])
    return data[start : start + int(entry["size"])].decode("utf-8")


def build_dom_patch(translations: dict[str, str]) -> str:
    mapping = json.dumps(translations, ensure_ascii=False, separators=(",", ":"))
    return f"""
;/*{MARKER}:{PATCH_VERSION}*/
(() => {{
  const MAP = {mapping};
  const SKIP = new Set(["SCRIPT", "STYLE", "NOSCRIPT", "CODE", "PRE"]);
  const shouldMask = location.protocol === "https:";
  let maskKey = null;
  let revealed = false;
  if (shouldMask) {{
    try {{
      maskKey = electron_1.webFrame.insertCSS(
        "html{{visibility:hidden!important;background:#0e1318!important}}"
        + "html::before{{content:'正在加载 Antigravity';visibility:visible!important;"
        + "position:fixed;inset:0;display:flex;align-items:center;justify-content:center;"
        + "font:13px system-ui,-apple-system,sans-serif;color:#888;background:#fafafa;"
        + "z-index:2147483647}}"
        + "@media(prefers-color-scheme:dark){{html::before{{color:#aaa;background:#131313}}}}"
      );
    }} catch (_) {{}}
  }}
  function reveal() {{
    if (revealed) return;
    revealed = true;
    document.documentElement?.setAttribute("data-antigravity-zh-ready", "true");
    if (maskKey) {{
      Promise.resolve(maskKey)
        .then(key => electron_1.webFrame.removeInsertedCSS(key))
        .catch(() => {{}});
    }}
  }}
  setTimeout(reveal, 12000);
  const normalize = value => String(value || "").replace(/\\s+/g, " ").trim();
  const dynamic = [
    [/^Select model, current: (.+)$/, "选择模型，当前：$1"],
    [/^(\\d+) conversations?$/, "$1 个对话"],
    [/^(\\d+) projects?$/, "$1 个项目"],
    [/^(\\d+) tasks?$/, "$1 个任务"],
    [/^(\\d+) agents? running$/, "$1 个智能体正在运行"],
    [/^(\\d+) selected$/, "已选择 $1 项"],
    [/^Delete (.+)\\?$/, "删除“$1”？"],
    [/^Archive (.+)\\?$/, "归档“$1”？"],
    [/^Open (.+)$/, "打开 $1"],
    [/^Add (.+)$/, "添加 $1"]
  ];
  function translate(value) {{
    const key = normalize(value);
    if (!key) return null;
    if (MAP[key]) return MAP[key];
    for (const [pattern, replacement] of dynamic) {{
      if (pattern.test(key)) return key.replace(pattern, replacement);
    }}
    return null;
  }}
  function replaceText(node) {{
    const parent = node.parentElement;
    if (!parent || SKIP.has(parent.tagName) || parent.closest("code,pre,[contenteditable=true]")) return false;
    const translated = translate(node.nodeValue);
    if (!translated) return false;
    const original = node.nodeValue;
    const leading = original.match(/^\\s*/)?.[0] || "";
    const trailing = original.match(/\\s*$/)?.[0] || "";
    node.nodeValue = leading + translated + trailing;
    return true;
  }}
  function translateElement(element) {{
    if (!(element instanceof Element)) return 0;
    let changes = 0;
    for (const attr of ["aria-label", "title", "placeholder", "alt"]) {{
      const value = element.getAttribute(attr);
      const translated = translate(value);
      if (translated) {{
        element.setAttribute(attr, translated);
        changes++;
      }}
    }}
    if (element.matches("input[type=button],input[type=submit]")) {{
      const translated = translate(element.value);
      if (translated) {{
        element.value = translated;
        changes++;
      }}
    }}
    return changes;
  }}
  function revealWhenTranslated(changes) {{
    const hasChinese = /[\\u3400-\\u9fff]/.test(document.body?.innerText || "");
    if (changes > 0 || hasChinese) {{
      requestAnimationFrame(() => requestAnimationFrame(reveal));
    }}
  }}
  function scan(root = document) {{
    let changes = 0;
    try {{
      const walker = document.createTreeWalker(root, NodeFilter.SHOW_TEXT);
      let node;
      while ((node = walker.nextNode())) {{
        if (replaceText(node)) changes++;
      }}
      if (root instanceof Element) changes += translateElement(root);
      root.querySelectorAll?.("[aria-label],[title],[placeholder],[alt],input[type=button],input[type=submit]")
        .forEach(element => {{ changes += translateElement(element); }});
      document.documentElement.lang = "zh-CN";
    }} catch (_) {{}}
    revealWhenTranslated(changes);
    return changes;
  }}
  function start() {{
    scan(document);
    let timer;
    new MutationObserver(records => {{
      clearTimeout(timer);
      timer = setTimeout(() => {{
        let changes = 0;
        for (const record of records) {{
          if (record.type === "characterData" && replaceText(record.target)) changes++;
          for (const node of record.addedNodes) {{
            if (node.nodeType === Node.TEXT_NODE && replaceText(node)) changes++;
            else if (node.nodeType === Node.ELEMENT_NODE) changes += scan(node);
          }}
          if (record.target instanceof Element) changes += translateElement(record.target);
        }}
        revealWhenTranslated(changes);
      }}, 20);
    }}).observe(document.documentElement, {{
      subtree: true,
      childList: true,
      characterData: true,
      attributes: true,
      attributeFilter: ["aria-label", "title", "placeholder", "alt", "value"]
    }});
    setInterval(() => scan(document), 1500);
  }}
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", start, {{once: true}});
  else start();
}})();
"""


SHELL_REPLACEMENTS = {
    "dist/main.js": {
        "'New Window'": "'新建窗口'",
        "'No agents running'": "'没有正在运行的智能体'",
        "'Quit'": "'退出'",
        "'Confirm Quit'": "'确认退出'",
        "'Are you sure you want to quit?'": "'确定要退出吗？'",
        "'There may be agents or background tasks running.'": "'可能仍有智能体或后台任务正在运行。'",
    },
    "dist/menu.js": {
        "'New Window'": "'新建窗口'",
        "'Docs'": "'文档'",
    },
    "dist/loadingOverlay.js": {
        "Loading Antigravity": "正在加载 Antigravity",
    },
}


NATIVE_MENU_PATCH = r'''
    const zhMenuLabels = {
        'File': '文件',
        'Edit': '编辑',
        'View': '显示',
        'Window': '窗口',
        'Help': '帮助',
        'About Antigravity': '关于 Antigravity',
        'Services': '服务',
        'Hide Antigravity': '隐藏 Antigravity',
        'Hide Others': '隐藏其他',
        'Show All': '全部显示',
        'Quit Antigravity': '退出 Antigravity',
        'Undo': '撤销',
        'Redo': '重做',
        'Cut': '剪切',
        'Copy': '复制',
        'Paste': '粘贴',
        'Paste and Match Style': '粘贴并匹配样式',
        'Delete': '删除',
        'Select All': '全选',
        'Speech': '语音',
        'Start Speaking': '开始朗读',
        'Stop Speaking': '停止朗读',
        'Reload': '重新载入',
        'Force Reload': '强制重新载入',
        'Actual Size': '实际大小',
        'Zoom In': '放大',
        'Zoom Out': '缩小',
        'Toggle Full Screen': '切换全屏',
        'Minimize': '最小化',
        'Zoom': '缩放',
        'Bring All to Front': '前置全部窗口',
        'Close': '关闭',
        'New Window': '新建窗口',
        'Check for Updates': '检查更新',
        'Docs': '文档'
    };
    const translateMenu = (instance) => {
        instance.items?.forEach((item) => {
            if (zhMenuLabels[item.label]) item.label = zhMenuLabels[item.label];
            if (item.submenu) translateMenu(item.submenu);
        });
    };
    translateMenu(menu);
'''


def patch_native_menu(app: Path) -> None:
    file_path = "dist/menu.js"
    text = read_asar_file(app, file_path)
    anchor = "    // Re-apply the menu so the change takes effect.\n"
    if anchor not in text:
        raise SystemExit("当前版本的原生菜单结构不兼容，已停止安装。")
    text = text.replace(anchor, NATIVE_MENU_PATCH + "\n" + anchor, 1)
    replace_asar_file(app, file_path, text.encode("utf-8"))
    log("已汉化 macOS 原生菜单")


def patch_app(app: Path, translations: dict[str, str]) -> None:
    preload_path = "dist/preload.js"
    preload = read_asar_file(app, preload_path)
    if MARKER in preload:
        raise SystemExit("检测到应用已经安装本补丁。请先恢复原版，或使用安装器重新安装。")
    replace_asar_file(app, preload_path, (preload + build_dom_patch(translations)).encode("utf-8"))
    log("已注入主界面简体中文翻译层")

    for file_path, replacements in SHELL_REPLACEMENTS.items():
        text = read_asar_file(app, file_path)
        changed = 0
        for source, target in replacements.items():
            if source in text:
                text = text.replace(source, target)
                changed += 1
        if changed:
            replace_asar_file(app, file_path, text.encode("utf-8"))
            log(f"已汉化外壳文本：{file_path}（{changed} 项）")
    patch_native_menu(app)


def load_entitlements(path: Path) -> dict[str, Any]:
    result = subprocess.run(
        ["codesign", "-d", "--entitlements", ":-", str(path)],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        check=False,
    )
    if result.returncode != 0 or not result.stdout.strip():
        return {}
    try:
        value = plistlib.loads(result.stdout)
        return value if isinstance(value, dict) else {}
    except Exception:
        return {}


def sign_app(app: Path) -> None:
    log("正在使用本机 ad-hoc 签名，并保留应用权限…")
    entitlements = load_entitlements(app)
    with tempfile.NamedTemporaryFile(suffix=".plist", delete=False) as f:
        entitlements_path = Path(f.name)
        plistlib.dump(entitlements, f)
    try:
        result = run(
            [
                "codesign",
                "--force",
                "--deep",
                "--sign",
                "-",
                "--entitlements",
                str(entitlements_path),
                str(app),
            ],
            check=False,
        )
        if result.returncode != 0:
            print(result.stdout)
            raise SystemExit("应用签名失败。")
    finally:
        entitlements_path.unlink(missing_ok=True)
    run(["xattr", "-dr", "com.apple.quarantine", str(app)], check=False)


def verify(app: Path) -> None:
    preload = read_asar_file(app, "dist/preload.js")
    if MARKER not in preload or "新建对话" not in preload:
        raise SystemExit("翻译注入验证失败。")
    result = run(["codesign", "--verify", "--deep", "--strict", "--verbose=2", str(app)], check=False)
    if result.returncode != 0:
        print(result.stdout)
        raise SystemExit("签名验证失败。")
    log("补丁内容与应用签名验证通过")


def quit_app() -> None:
    run(["osascript", "-e", 'tell application "Antigravity" to quit'], check=False)
    time.sleep(1)


def backups(app: Path) -> list[Path]:
    return sorted(p for p in app.parent.glob(BACKUP_GLOB) if p.is_dir())


def app_has_patch(app: Path) -> bool:
    if not app.exists():
        return False
    try:
        return MARKER in read_asar_file(app, "dist/preload.js")
    except Exception:
        return False


def install(app: Path, user_home: Path, dry_run: bool, launch: bool) -> None:
    del user_home
    if not app.exists():
        raise SystemExit(f"没有找到 Antigravity 主应用：{app}")
    if not TRANSLATIONS_PATH.exists():
        raise SystemExit(f"缺少翻译资源：{TRANSLATIONS_PATH}")

    info = plistlib.loads((app / "Contents/Info.plist").read_bytes())
    bundle_id = info.get("CFBundleIdentifier")
    version = info.get("CFBundleShortVersionString", "未知")
    if bundle_id != "com.google.antigravity":
        raise SystemExit("目标不是 Antigravity 主应用，已停止。")
    log(f"检测到 Antigravity {version}")

    existing = backups(app)
    if existing and app_has_patch(app):
        if dry_run:
            log(f"[预检] 检测到旧补丁，将先从备份恢复原版：{existing[0]}")
            source_app = existing[0]
        else:
            log("检测到旧版中文补丁，正在自动恢复原版后升级…")
            restore(app, dry_run=False, launch=False)
            source_app = app
    elif existing:
        raise SystemExit(
            f"检测到备份但当前应用不是本项目补丁：{existing[0]}。为避免覆盖未知状态，已停止安装。"
        )
    else:
        source_app = app

    translations = json.loads(TRANSLATIONS_PATH.read_text(encoding="utf-8"))
    if not dry_run:
        quit_app()
    tmp_root = Path(tempfile.mkdtemp(prefix="antigravity-zh-CN."))
    patched = tmp_root / "Antigravity.app"
    log("正在复制应用到临时工作区…")
    run(["ditto", str(source_app), str(patched)])
    patch_app(patched, translations)
    sign_app(patched)
    verify(patched)

    stamp = dt.datetime.now().strftime("%Y%m%d-%H%M%S")
    backup = app.with_name(f"Antigravity.backup-before-zh-CN-{stamp}.app")
    if dry_run:
        log(f"[预检] 将备份：{app} -> {backup}")
        log(f"[预检] 将安装：{patched} -> {app}")
        log("[预检] 未替换任何应用")
        return

    log(f"正在备份原版：{backup}")
    shutil.move(str(app), str(backup))
    try:
        shutil.move(str(patched), str(app))
    except Exception:
        if not app.exists() and backup.exists():
            shutil.move(str(backup), str(app))
        raise
    log("简体中文补丁安装完成")
    if launch:
        run(["open", "-a", str(app)], check=False)


def restore(app: Path, dry_run: bool, launch: bool) -> None:
    found = backups(app)
    if not found:
        raise SystemExit("没有找到可恢复的 Antigravity 原版备份。")
    backup = found[0]
    if dry_run:
        log(f"[预检] 将恢复：{backup} -> {app}")
        return
    quit_app()
    current = app.with_name(f"Antigravity.patched-remove-{dt.datetime.now():%Y%m%d-%H%M%S}.app")
    if app.exists():
        shutil.move(str(app), str(current))
    try:
        shutil.move(str(backup), str(app))
        if current.exists():
            shutil.rmtree(current)
        for extra in found[1:]:
            shutil.rmtree(extra)
    except Exception:
        if current.exists() and not app.exists():
            shutil.move(str(current), str(app))
        raise
    log("已恢复原版 Antigravity")
    if launch:
        run(["open", "-a", str(app)], check=False)


def main() -> int:
    parser = argparse.ArgumentParser(description="Antigravity 主应用简体中文补丁")
    parser.add_argument("--app", type=Path, default=APP_DEFAULT)
    parser.add_argument("--user-home", type=Path, default=Path.home())
    parser.add_argument("--restore", action="store_true")
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--launch", action="store_true")
    args = parser.parse_args()

    if os.geteuid() != 0 and str(args.app).startswith("/Applications/") and not args.dry_run:
        raise SystemExit("替换 /Applications 中的应用需要使用 sudo。")
    if args.restore:
        restore(args.app, args.dry_run, args.launch)
    else:
        install(args.app, args.user_home, args.dry_run, args.launch)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
