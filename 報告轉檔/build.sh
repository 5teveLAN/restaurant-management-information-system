#!/usr/bin/env bash
# 用法: ./build.sh <file.md>  ->  <file>.odt（已套用專研格式規範）與 <file>.pdf（與 md 同目錄）
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
MD="${1:?usage: ./build.sh <file.md>}"
BASE="${MD%.md}"
DIR="$(cd "$(dirname "$MD")" && pwd)"
NAME="$(basename "$BASE")"

cd "$DIR"
rm -f "$NAME.odt" "$NAME.pdf" "$NAME.rendered.md" "$NAME.rendered.odt"

# 每次用獨立的 LibreOffice 設定檔，避免與已開啟的 GUI 或其他 build 互搶鎖
LO_PROFILE="file:///tmp/lo-build-$$"
trap 'rm -rf "/tmp/lo-build-$$"' EXIT
soffice() { command soffice "-env:UserInstallation=$LO_PROFILE" "$@"; }

# 0) 若有 ```mermaid 區塊，先渲染成 PNG 並產生置換後的新 md
python3 "$SCRIPT_DIR/render_mermaid.py" "$NAME.md" "$NAME.rendered.md"

# 1) Markdown -> ODT（LibreOffice 26 原生支援 Markdown 匯入）
soffice --headless --convert-to odt --outdir . "$NAME.rendered.md"

# 2) 依「專研報告格式規範」套用樣式並嵌入圖片
python3 "$SCRIPT_DIR/apply_format.py" "$NAME.rendered.odt"
mv "$NAME.rendered.odt" "$NAME.odt"
rm -f "$NAME.rendered.md"

# 2b) 在「目錄／圖目錄／表目錄」標題後插入 Writer 索引並更新頁碼（需要 python3-uno）
python3 "$SCRIPT_DIR/insert_indexes.py" "$NAME.odt"

# 3) 轉 PDF 供檢查
soffice --headless --convert-to pdf --outdir . "$NAME.odt"

echo "完成: $DIR/$NAME.odt 與 $DIR/$NAME.pdf"
