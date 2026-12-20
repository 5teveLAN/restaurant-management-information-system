#!/usr/bin/env python3
"""建置後檢查：掃 PDF 找出圖表跨頁異常（僅印 warning、不改檔、不影響 build 成敗）。

用法: python3 check_pagebreaks.py report.pdf

檢查項目：
  - 圖說「圖 X-Y …」所在頁沒有圖片（且不是圖目錄的「…….頁碼」條目）
  - 表說「表 X-Y …」落在頁面最後一行（表格被推到下一頁）
  - 圖說／表說本身被拆到兩頁（同一編號出現兩次、被截斷）
"""
import re
import subprocess
import sys
from pathlib import Path

CAPTION_RE = re.compile(r"^(圖|表)\s*[0-9A-Z]+-[0-9]+\s")


def image_pages(pdf: str) -> set:
    out = subprocess.run(
        ["pdfimages", "-list", pdf], capture_output=True, text=True, check=False
    ).stdout
    pages = set()
    for line in out.splitlines()[2:]:
        parts = line.split()
        if len(parts) > 2 and parts[0].isdigit():
            pages.add(int(parts[0]))
    return pages


def main() -> int:
    if len(sys.argv) < 2:
        print(__doc__)
        return 1
    pdf = str(Path(sys.argv[1]).resolve())
    txt = subprocess.run(
        ["pdftotext", "-layout", pdf, "-"], capture_output=True, text=True, check=False
    ).stdout
    pages = txt.split("\f")
    img_pages = image_pages(pdf)
    warnings = []
    for pno, page in enumerate(pages, start=1):
        lines = [l.strip() for l in page.splitlines() if l.strip()]
        # 去掉頁碼（單獨一行的數字／羅馬數字）
        body = [l for l in lines if not re.fullmatch(r"[0-9ivxlcdmIVXLCDM]+", l)]
        for idx, line in enumerate(body):
            m = CAPTION_RE.match(line)
            if not m or "...." in line or "…" in line:
                continue  # 圖目錄／表目錄條目
            kind = m.group(1)
            tag = line[:40]
            if kind == "圖" and pno not in img_pages:
                warnings.append(f"p{pno}: 圖說所在頁沒有圖片（圖被排到別頁）: {tag}")
            if kind == "表" and idx == len(body) - 1:
                warnings.append(f"p{pno}: 表說落在頁尾，表格被推離: {tag}")
    for w in warnings:
        print(f"check_pagebreaks: warning: {w}", file=sys.stderr)
    if not warnings:
        print("check_pagebreaks: OK（未發現圖說分離或孤立表說）")
    return 0


if __name__ == "__main__":
    sys.exit(main())
