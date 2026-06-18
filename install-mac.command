#!/bin/bash
set -euo pipefail

DIR="$(cd "$(dirname "$0")" && pwd)"
PYTHON="/usr/bin/python3"
PATCHER="$DIR/scripts/patch_antigravity_zh_cn.py"

if [ ! -x "$PYTHON" ]; then
  PYTHON="$(command -v python3)"
fi

echo "Antigravity 主应用简体中文补丁"
echo
echo "请选择操作："
echo "  [1] 安装 / 更新简体中文补丁"
echo "  [2] 恢复原版 / 卸载补丁"
echo
read -rp "请输入选项 [1/2，默认 1]: " choice

case "${choice:-1}" in
  2) ACTION="restore" ;;
  *) ACTION="install" ;;
esac

DRY_RUN_ARG=""
if [ "${1:-}" = "--dry-run" ]; then
  DRY_RUN_ARG="--dry-run"
fi

if [ "$(id -u)" -ne 0 ] && [ -z "$DRY_RUN_ARG" ]; then
  echo
  echo "需要管理员权限来替换 /Applications/Antigravity.app。"
  echo "请按提示输入这台 Mac 的登录密码。"
  echo
  if [ "$ACTION" = "restore" ]; then
    sudo "$PYTHON" "$PATCHER" --user-home "$HOME" --restore --launch
  else
    sudo "$PYTHON" "$PATCHER" --user-home "$HOME" --launch
  fi
else
  if [ "$ACTION" = "restore" ]; then
    "$PYTHON" "$PATCHER" --user-home "$HOME" --restore --launch ${DRY_RUN_ARG:+"$DRY_RUN_ARG"}
  else
    "$PYTHON" "$PATCHER" --user-home "$HOME" --launch ${DRY_RUN_ARG:+"$DRY_RUN_ARG"}
  fi
fi

echo
echo "完成。按回车退出。"
read -r _

