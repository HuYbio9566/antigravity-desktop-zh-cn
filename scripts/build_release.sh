#!/bin/bash
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
VERSION="${1:-0.1.0}"
OUT="${2:-$ROOT/dist}"
NAME="antigravity-desktop-zh-cn-v${VERSION}"
STAGE="$(mktemp -d)"

trap 'rm -rf "$STAGE"' EXIT

mkdir -p "$OUT" "$STAGE/$NAME"
cp "$ROOT/README.md" "$STAGE/$NAME/"
cp "$ROOT/README_EN.md" "$STAGE/$NAME/"
cp "$ROOT/LICENSE" "$STAGE/$NAME/"
cp "$ROOT/CHANGELOG.md" "$STAGE/$NAME/"
cp "$ROOT/install-mac.command" "$STAGE/$NAME/"
mkdir -p "$STAGE/$NAME/resources" "$STAGE/$NAME/scripts"
cp "$ROOT/resources/zh-CN.json" "$STAGE/$NAME/resources/"
cp "$ROOT/scripts/patch_antigravity_zh_cn.py" "$STAGE/$NAME/scripts/"

chmod +x "$STAGE/$NAME/install-mac.command"
chmod +x "$STAGE/$NAME/scripts/patch_antigravity_zh_cn.py"

rm -f "$OUT/$NAME.zip"
(
  cd "$STAGE"
  COPYFILE_DISABLE=1 zip -qr "$OUT/$NAME.zip" "$NAME" \
    -x '*.DS_Store' '__MACOSX/*' '*/__pycache__/*' '*.pyc'
)
(
  cd "$OUT"
  shasum -a 256 "$NAME.zip" > "$NAME.zip.sha256"
)

echo "Built $OUT/$NAME.zip"
