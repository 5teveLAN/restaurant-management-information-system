#!/usr/bin/env bash
# 用法: ./build.sh <file.md>  ->  <file>.odt（已套用專研格式規範）與 <file>.pdf（與 md 同目錄）
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
MD="${1:?usage: ./build.sh <file.md>}"
BASE="${MD%.md}"
DIR="$(cd "$(dirname "$MD")" && pwd)"
NAME="$(basename "$BASE")"

cd "$DIR"

# 同一份 md 同時只允許一個 build 在跑：兩個 soffice 同時 rm/寫 <name>.odt、<name>.pdf 會失敗
# （Error: Please verify input parameters... impl_store <.../report.pdf> failed: 0x11b(Error Area:Io Class:Abort Code:27)）
# 第二個 build 會在這裡等第一個跑完（鎖隨 process 結束自動釋放）。
LOCK_FILE="/tmp/build-lock-$(printf '%s' "$DIR/$NAME" | md5sum | cut -c1-12).lock"
exec 9>"$LOCK_FILE"
if ! flock -n 9; then
  echo "build.sh: 另一個 build 正在處理 $MD，等它結束…"
  flock 9
fi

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

# 3b) 圖表跨頁檢查（只印 warning，不影響建置）
python3 "$SCRIPT_DIR/check_pagebreaks.py" "$NAME.pdf"

echo "完成: $DIR/$NAME.odt 與 $DIR/$NAME.pdf"
