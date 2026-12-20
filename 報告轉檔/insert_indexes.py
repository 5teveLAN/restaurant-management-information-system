#!/usr/bin/env python3
"""在 ODT 的「目錄／圖目錄／表目錄」標題後插入 Writer 索引（TOC / 圖目錄 / 表目錄），
更新頁碼後存回 ODT。

用法: python3 insert_indexes.py report.odt

- 需要 python3 的 UNO 綁定（`import uno`）與 soffice；會用獨立的
  UserInstallation 起一個 headless soffice，透過 socket 連線（不影響已開的 GUI）。
- 目錄：大綱層級 1～3 的標題（Heading 1/2/3）。
- 圖目錄／表目錄：以段落樣式 FigureCaption／TableCaption 收集（ContentIndex 的
  LevelParagraphStyles），所以圖說／表說段落本身就是條目（含「圖 2-1 名稱」全文）。
- 三個索引都插入後才統一 update（否則先算的頁碼會因後續索引佔頁而過期）。
- 索引標題 (Title) 留空，標題文字由 md 的 FrontPageTitle 段落提供。
- 產出的 ODT 是「已填好條目與頁碼」的狀態，Word/Writer 開起來就看得到；
  若之後手動改內容，記得在 Writer「工具 → 更新 → 全部更新」。
"""
import os
import shutil
import socket
import subprocess
import sys
import tempfile
import time
import zipfile
from pathlib import Path

import uno  # python3-uno（LibreOffice 的 Python UNO 綁定），要先 import 才能 import com.sun.star.*
from com.sun.star.beans import PropertyValue

TOC_LEVELS = 3  # 目錄收錄到大綱層級 3（章、節、小節）
INDEX_SPECS = (
    # (FrontPageTitle 標題文字, 索引種類, 對應段落樣式)
    ("目錄", "toc", None),
    ("圖目錄", "figures", "FigureCaption"),
    ("表目錄", "tables", "TableCaption"),
)


def prop(name, value):
    p = PropertyValue()
    p.Name = name
    p.Value = value
    return p


def free_port():
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def make_index(doc, kind, style):
    """建立 ContentIndex 物件並設定收集方式。"""
    idx = doc.createInstance("com.sun.star.text.ContentIndex")
    idx.Title = ""          # 標題由 md 的「目錄／圖目錄／表目錄」段落提供
    idx.CreateFromMarks = False
    if kind == "toc":
        idx.CreateFromOutline = True
        idx.CreateFromLevelParagraphStyles = False
        idx.Level = TOC_LEVELS
    else:
        idx.CreateFromOutline = False
        idx.CreateFromLevelParagraphStyles = True
        idx.Level = 1
        # LevelParagraphStyles 是唯讀的 XIndexReplace（service DocumentIndexParagraphStyles），
        # 要透過 replaceByIndex 指定每一層要收集哪些段落樣式。
        uno.invoke(
            idx.LevelParagraphStyles, "replaceByIndex", (0, uno.Any("[]string", (style,)))
        )
    return idx


def insert_indexes(odt_path: Path) -> int:
    """在 odt_path 插入索引並存回；回傳插入的索引數量。"""
    odt_path = odt_path.resolve()
    soffice = shutil.which("soffice") or shutil.which("libreoffice")
    if not soffice:
        sys.exit("找不到 soffice")

    port = free_port()
    profile = tempfile.mkdtemp(prefix="lo-index-")
    proc = subprocess.Popen(
        [
            soffice,
            f"-env:UserInstallation=file://{profile}",
            "--headless",
            "--invisible",
            "--nologo",
            "--nodefault",
            "--norestore",
            "--nolockcheck",
            f"--accept=socket,host=127.0.0.1,port={port};urp;",
        ],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )

    doc = None
    desktop = None
    try:
        local = uno.getComponentContext()
        resolver = local.ServiceManager.createInstanceWithContext(
            "com.sun.star.bridge.UnoUrlResolver", local
        )
        ctx = None
        for _ in range(60):
            try:
                ctx = resolver.resolve(
                    f"uno:socket,host=127.0.0.1,port={port};urp;StarOffice.ComponentContext"
                )
                break
            except Exception:
                time.sleep(1)
        if ctx is None:
            sys.exit("無法連上 headless soffice（UNO socket）")
        time.sleep(1)
        desktop = ctx.ServiceManager.createInstanceWithContext(
            "com.sun.star.frame.Desktop", ctx
        )
        for _ in range(30):
            doc = desktop.loadComponentFromURL(
                odt_path.as_uri(), "_blank", 0, (prop("Hidden", True),)
            )
            if doc is not None:
                break
            time.sleep(1)
        if doc is None:
            sys.exit(f"LibreOffice 無法開啟 {odt_path}")

        text = doc.getText()

        # 舊索引（若有的話）先移除，讓腳本可重複執行
        old_indexes = doc.getDocumentIndexes()
        for i in reversed(range(old_indexes.getCount())):
            text.removeTextContent(old_indexes.getByIndex(i))

        # 找 FrontPageTitle 段落（目錄／圖目錄／表目錄）
        heads = {}
        enum = text.createEnumeration()
        while enum.hasMoreElements():
            par = enum.nextElement()
            try:
                if par.ParaStyleName == "FrontPageTitle":
                    heads.setdefault(par.getString().strip(), par.getEnd())
            except Exception:
                pass

        inserted = []
        for title, kind, style in INDEX_SPECS:
            anchor = heads.get(title)
            if anchor is None:
                print(f"insert_indexes: 找不到「{title}」標題，略過", file=sys.stderr)
                continue
            cur = text.createTextCursorByRange(anchor)
            idx = make_index(doc, kind, style)
            text.insertTextContent(cur, idx, False)
            inserted.append((title, idx))

        if not inserted:
            return 0

        # 全部插入後統一更新（更新兩輪，讓頁碼在索引自身佔頁後收斂）
        indexes = doc.getDocumentIndexes()
        for _ in range(2):
            for i in range(indexes.getCount()):
                indexes.getByIndex(i).update()

        tmp = odt_path.with_name(odt_path.stem + ".indexed.odt")
        try:
            doc.storeToURL(tmp.as_uri(), (prop("FilterName", "writer8"),))
            doc.close(True)
            doc = None
            os.replace(tmp, odt_path)
        finally:
            if tmp.exists():
                tmp.unlink()
        print(
            f"insert_indexes: 已插入 {len(inserted)} 個索引 "
            f"({', '.join(t for t, _ in inserted)})"
        )
        return len(inserted)
    finally:
        if doc is not None:
            try:
                doc.close(True)
            except Exception:
                pass
        if desktop is not None:
            try:
                desktop.terminate()
            except Exception:
                pass
        try:
            proc.wait(timeout=30)
        except Exception:
            proc.terminate()
        shutil.rmtree(profile, ignore_errors=True)


def main():
    if len(sys.argv) < 2:
        print(__doc__)
        sys.exit(1)
    path = Path(sys.argv[1])
    if not path.is_file():
        sys.exit(f"找不到檔案: {path}")
    # 先確認是含 FrontPageTitle 佔位的 ODT，沒有就直接跳過（不啟動 LibreOffice）
    with zipfile.ZipFile(path) as z:
        content = z.read("content.xml").decode("utf-8")
    if 'text:style-name="FrontPageTitle"' not in content:
        print("insert_indexes: 沒有 FrontPageTitle 佔位標題，略過")
        return
    insert_indexes(path)


if __name__ == "__main__":
    main()
