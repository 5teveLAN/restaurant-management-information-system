#!/usr/bin/env python3
"""將 Markdown 內的 ```mermaid 區塊渲染成 PNG，輸出置換後的新 Markdown。

用法: python3 render_mermaid.py input.md output.md

- 每個 ```mermaid 區塊 -> 報告轉檔/mermaid/mermaid_<內容雜湊>.png（內容沒變就重用快取）
- 區塊會被替換成 ![](報告轉檔/mermaid/mermaid_xxx.png)（相對 md 的相對路徑），
  後面的「圖 X-Y ...」圖說行照常由 apply_format.py 處理
- 需要 tools/ 內已安裝 @mermaid-js/mermaid-cli（npm install）與 tools/puppeteer-config.json
- `sequenceDiagram` 與 `usecase`（use case 圖）改走 mermaid 13（tools/render_mermaid13.cjs）
"""
import hashlib
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent
MMDC = ROOT / "tools" / "node_modules" / ".bin" / "mmdc"
MERMAID13_RENDERER = ROOT / "tools" / "render_mermaid13.cjs"
PUPPETEER_CONFIG = ROOT / "tools" / "puppeteer-config.json"
MERMAID_CONFIG = ROOT / "tools" / "mermaid-config.json"
# mermaid PNG 的輸出資料夾（在報告轉檔/ 底下，不管 md 放在哪都放這裡）
MERMAID_DIR = ROOT / "mermaid"

# ```mermaid ... ``` 或 ~~~mermaid ... ~~~
BLOCK_RE = re.compile(
    r"^(```|~~~)[ \t]*mermaid[ \t]*\r?\n(.*?)^\1[ \t]*$", re.S | re.M
)

FM_RE = re.compile(r"\A---[ \t]*\r?\n(.*?)\r?\n---[ \t]*(?:\r?\n|\Z)", re.S)

# 區塊第一行有 `%% swimlane` 時改走 render_swimlane.py（雙泳道直式活動圖，版型同 E16 原圖）
SWIMLANE_RE = re.compile(r"^[ \t]*%%[ \t]*swimlane\b", re.M)
SWIMLANE_SCALE = 2

# sequenceDiagram / usecase 改走 mermaid 13：
# - sequenceDiagram：mmdc 12.2.0 內建的 mermaid 12 不支援標籤裡的 <u>...</u>
# - usecase（use case 圖，v13 起用 `usecase` 關鍵字；mermaid 12 只認 `usecase-beta`）：
#   actor 預設就是 UML 小人
SEQUENCE_RE = re.compile(r"^[ \t]*sequenceDiagram\b", re.M)
USECASE_RE = re.compile(r"^[ \t]*usecase(?:-beta)?\b", re.M)
MERMAID13_SCALE = 3
# participant / actor 宣告：participant ID as 顯示名稱
PARTICIPANT_RE = re.compile(r"^(\s*)(participant|actor)(\s+)([^\s@{]+)(\s+as\s+)(.+?)\s*$")


def _underline_sequence_instances(code: str) -> str:
    """把 sequence 圖的物件實例 lifeline 自動加上 UML 底線。

    UML 慣例：`:類別` 或 `物件:類別` 這種實例名稱要加底線（`actor 員工` 這種角色名稱不加）。
    標籤裡已經有 `<u>` 或 HTML 標籤就不重複包；訊息、note 的其他文字不自動加底線，
    需要時在 mermaid 原始碼自己寫 `<u>...</u>`。
    """
    out = []
    for line in code.splitlines():
        m = PARTICIPANT_RE.match(line)
        if m:
            indent, kind, sp, pid, as_kw, label = m.groups()
            bare = label.strip().strip('"')
            is_instance = bare.startswith(":") or bool(
                re.match(r"^[^\s:：]+:[^\s:]", bare)
            )
            if is_instance and "<u>" not in label and "<" not in label:
                label = f"<u>{label}</u>"
            line = f"{indent}{kind}{sp}{pid}{as_kw}{label}"
        out.append(line)
    return "\n".join(out) + "\n"


def _mermaid13_version() -> str:
    """tools/node_modules/mermaid（v13）版本，進 sequence 圖的快取 key。"""
    try:
        import json

        pkg = ROOT / "tools" / "node_modules" / "mermaid" / "package.json"
        return json.loads(pkg.read_text(encoding="utf-8")).get("version", "")
    except (OSError, ValueError):
        return ""


def parse_frontmatter(md: str) -> dict:
    """讀第一行 YAML front matter，只支援 title / tags（list）與 members / date 等簡單鍵。"""
    m = FM_RE.match(md)
    if not m:
        return {}
    data: dict = {}
    key = None
    for raw in m.group(1).splitlines():
        line = raw.rstrip()
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        if line[0] in " \t" and key:
            val = line.strip()
            if val.startswith("- "):
                val = val[2:].strip()
            if isinstance(data.get(key), list):
                data[key].append(val)
            else:
                data[key] = [val]
            continue
        if ":" in line:
            k, v = line.split(":", 1)
            key = k.strip()
            v = v.strip()
            data[key] = v if v else []
    return data


def _first(data: dict, *keys):
    """回傳第一個有值的 front matter 欄位（中英文鍵都支援）。"""
    for k in keys:
        v = data.get(k)
        if v:
            return v
    return None


def _join(val) -> str:
    """list 欄位（如組員）以「、」連接。"""
    if isinstance(val, list):
        return "、".join(str(v) for v in val)
    return str(val)


# 封面空白行數：課程名下面留 5 行行距；指導教授到日期之間留空白把日期推到頁底
COVER_COURSE_GAP = 5
COVER_DATE_GAP = 12
COVER_BLANK = "　"  # 全形空白，當作空白段落（apply_format.py 會轉成 CoverBlank 樣式）


def build_front_matter(md: str, data: dict) -> str | None:
    """用 front matter 產生封面與前置頁（取代原本手打在 md 裡的封面／目錄／圖目錄／表目錄）。

    封面（中英文鍵都支援；值為 list 時以「、」連接）欄位順序：
      - 課程名 / 課程名稱 / course   → 課程名文字（`##`，apply_format 轉成 CoverCourse）
      - （5 行空白行距）
      - 專案名 / 專題名稱 / 題目 / title → 專題名稱大字（`#`，apply_format 轉成 CoverHeading 28pt 粗體）
      - （空一行）
      - 組員 / members               → 「組員：A、B、C」
      - 指導教授 / 指導老師 / teacher  → 「指導教授：…」
      - （空白行推到頁底）
      - 日期 / date                   → 日期文字（無標籤，`###`，apply_format 轉成 CoverDate：粗體＋分散對齊）
    前置頁：目錄、圖目錄、表目錄，md 只留標題，索引由 insert_indexes.py（UNO）插入。
    回傳 None 表示 front matter 沒有專題名稱（不是報告格式），維持原內容。
    """
    project = _first(data, "專案名", "專題名稱", "題目", "title")
    if not project:
        return None
    course = _first(data, "課程名", "課程名稱", "course")
    members = _first(data, "組員", "members")
    teacher = _first(data, "指導教授", "指導老師", "teacher")
    date = _first(data, "日期", "date")

    lines = []
    if course:
        lines.append(f"## {_join(course)}")
        lines.extend([COVER_BLANK] * COVER_COURSE_GAP)
    lines.append(f"# {_join(project)}")
    lines.append(COVER_BLANK)
    if members:
        lines.append(f"**組員：**{_join(members)}")
    if teacher:
        lines.append(f"**指導教授：**{_join(teacher)}")
    if date:
        lines.extend([COVER_BLANK] * COVER_DATE_GAP)
        # 日期不顯示「日期：」標籤；用 `###` 讓 apply_format.py 辨識並轉成 CoverDate 樣式
        lines.append(f"### {_join(date)}")
    front = "\n\n".join(lines) + "\n\n"
    # 目錄／圖目錄／表目錄：只留標題，索引內容由 insert_indexes.py（UNO）插入並更新頁碼。
    # 以 `#`（Heading 1）標示，apply_format.py 會把它們改成 FrontPageTitle 樣式的 <text:p>
    # （置中、不編入章節大綱、FrontMaster 頁樣式＝羅馬數字頁碼）。
    for heading in ("目錄", "圖目錄", "表目錄"):
        front += f"# {heading}\n\n"
    # front matter 之後、第一個 `# ` 標題之前的內容（舊的手打封面／目錄／HTML 註解）一律丟掉
    rest = FM_RE.sub("", md, count=1)
    m = re.search(r"^# ", rest, re.M)
    if m:
        rest = rest[m.start():]
    rest = rest.lstrip("\n")
    return front + rest


def _mmdc_version() -> str:
    """mmdc 版本（進快取 key，換版本會重畫）。"""
    try:
        r = subprocess.run([str(MMDC), "--version"], capture_output=True, text=True)
        return r.stdout.strip()
    except OSError:
        return ""


def _cache_key(code: str, cfg: str, ver: str, tag: str = "") -> str:
    """快取 key = 區塊內容 + mermaid-config.json + mmdc 版本（+ renderer 標記）。

    設定（字型等）或 mmdc 一改，所有圖自動重畫；沒改就重用 PNG。
    """
    h = hashlib.sha1()
    h.update(code.encode("utf-8"))
    h.update(b"\0")
    h.update(cfg.encode("utf-8"))
    h.update(b"\0")
    h.update(ver.encode("utf-8"))
    if tag:
        h.update(b"\0")
        h.update(tag.encode("utf-8"))
    return h.hexdigest()[:10]


def render(code: str, outdir: Path = MERMAID_DIR) -> Path:
    outdir.mkdir(parents=True, exist_ok=True)
    code = code.rstrip() + "\n"
    try:
        cfg = MERMAID_CONFIG.read_text(encoding="utf-8")
    except OSError:
        cfg = ""
    ver = _mmdc_version()
    swimlane = bool(SWIMLANE_RE.search(code))
    sequence = bool(SEQUENCE_RE.search(code))
    usecase = bool(USECASE_RE.search(code))
    mermaid13 = sequence or usecase
    if mermaid13:
        ver = f"{ver}|mermaid13:{_mermaid13_version()}"
    if swimlane:
        tag = "swimlane"
    elif sequence:
        tag = "sequence-mermaid13"
    elif usecase:
        tag = "usecase-mermaid13"
    else:
        tag = ""
    key = _cache_key(code, cfg, ver, tag=tag)
    png = outdir / f"mermaid_{key}.png"
    if png.is_file() and png.stat().st_size > 0:
        print(f"mermaid: 重用快取 {png.name}")
        return png
    # 向後相容：舊版 key 只算區塊內容（沒有 config/版本），
    # 若舊檔名的 PNG 還在且新 key 不存在，直接改名沿用，不必重畫。
    # sequence / usecase 不沿用（舊版是 mmdc 12 畫的：sequence 沒有底線；
    # usecase 只有 flowchart 做的替代圖，不是真的 use case 圖）。
    if not swimlane and not mermaid13:
        old_key = hashlib.sha1(code.encode("utf-8")).hexdigest()[:10]
        old_png = outdir / f"mermaid_{old_key}.png"
        if old_png.is_file() and old_png.stat().st_size > 0:
            old_png.rename(png)
            print(f"mermaid: 沿用舊快取 {old_png.name} -> {png.name}")
            return png
    if swimlane:
        # 雙泳道直式活動圖：改用 render_swimlane.py（不吃 mmdc，輸出同一套 PNG/快取）
        tmp_png = png.with_name(f"{png.stem}.{os.getpid()}.tmp.png")
        try:
            from render_swimlane import render_to_png

            render_to_png(code, tmp_png, scale=SWIMLANE_SCALE)
        except Exception as exc:  # noqa: BLE001 - 讓 build 失敗時看得到是哪張圖
            tmp_png.unlink(missing_ok=True)
            sys.exit(f"swimlane 渲染失敗（{exc}）:\n{code}")
        tmp_png.replace(png)
        print(f"mermaid: 輸出 {png.name}（swimlane）")
        return png
    if mermaid13:
        # sequenceDiagram：改用 mermaid 13（支援 participant/訊息/note 標籤裡的 <u> 底線），
        # 並把 `:類別` 這種實例 lifeline 依 UML 慣例自動加底線。
        # usecase：mermaid 13 才認得 `usecase` 關鍵字（actor 畫成 UML 小人）。
        if not MERMAID13_RENDERER.is_file():
            sys.exit(f"找不到 {MERMAID13_RENDERER}")
        kind = "sequence" if sequence else "usecase"
        src_code = _underline_sequence_instances(code) if sequence else code
        with tempfile.TemporaryDirectory() as td:
            mmd = Path(td) / "diagram.mmd"
            mmd.write_text(src_code, encoding="utf-8")
            tmp_png = Path(td) / "out.png"
            cmd = [
                "node",
                str(MERMAID13_RENDERER),
                str(mmd),
                str(tmp_png),
                str(MERMAID_CONFIG),
                str(PUPPETEER_CONFIG),
                str(MERMAID13_SCALE),
                "white",
            ]
            r = subprocess.run(cmd, capture_output=True, text=True)
            if r.returncode != 0 or not tmp_png.is_file() or tmp_png.stat().st_size == 0:
                sys.stderr.write(r.stdout + r.stderr)
                sys.exit(f"mermaid 13（{kind}）渲染失敗:\n{code}")
            shutil.move(str(tmp_png), str(png))
        print(f"mermaid: 輸出 {png.name}（{kind}, mermaid 13）")
        return png
    if not MMDC.is_file():
        sys.exit(
            "找不到 mmdc：請在 tools/ 執行 `npm install @mermaid-js/mermaid-cli`"
            "（可加 PUPPETEER_SKIP_DOWNLOAD=1），並確認 tools/puppeteer-config.json 的 "
            "executablePath 指向可用的 Chrome/Chromium。"
        )
    with tempfile.TemporaryDirectory() as td:
        mmd = Path(td) / "diagram.mmd"
        mmd.write_text(code, encoding="utf-8")
        tmp_png = Path(td) / "out.png"
        cmd = [
            str(MMDC),
            "-i",
            str(mmd),
            "-o",
            str(tmp_png),
            "-p",
            str(PUPPETEER_CONFIG),
            "-c",
            str(MERMAID_CONFIG),
            "-b",
            "white",
            "-s",
            "3",
        ]
        r = subprocess.run(cmd, capture_output=True, text=True)
        if r.returncode != 0 or not tmp_png.is_file() or tmp_png.stat().st_size == 0:
            sys.stderr.write(r.stdout + r.stderr)
            sys.exit(f"mermaid 渲染失敗:\n{code}")
        shutil.move(str(tmp_png), str(png))
    print(f"mermaid: 輸出 {png.name}")
    return png


def main() -> None:
    if len(sys.argv) < 3:
        print(__doc__)
        sys.exit(1)
    src = Path(sys.argv[1]).resolve()
    dst = Path(sys.argv[2]).resolve()
    md = src.read_text(encoding="utf-8")

    count = 0

    def repl(m: re.Match) -> str:
        nonlocal count
        code = m.group(2)
        if not code.strip():
            return m.group(0)
        count += 1
        png = render(code)
        # 圖片一律放 報告轉檔/mermaid/，連結用相對於 md 的路徑。
        # 注意：LibreOffice 匯入時會把連結式圖片的路徑拆成「目錄前綴 + 檔名」，
        # 含子目錄的路徑（如 報告轉檔/mermaid/mermaid_x.png）會變成
        # xlink:href="../報告轉檔/mermaid/mermaid_x.png"，apply_format.py 的圖片嵌入
        # 會依實際檔案位置對應回 Pictures/ 裡的路徑。
        rel = Path(os.path.relpath(png, src.parent)).as_posix()
        return f"![]({rel})"

    out = BLOCK_RE.sub(repl, md)
    # 有 YAML front matter（title）時，封面／目錄／圖目錄／表目錄由 front matter 產生，
    # 不再手打在 md 裡（見 build_front_matter）。
    front = build_front_matter(out, parse_frontmatter(md))
    if front is not None:
        out = front
        print("render_mermaid: 已依 YAML front matter 產生封面與目錄標題")
    dst.write_text(out, encoding="utf-8")
    print(f"render_mermaid: 處理 {count} 個 mermaid 區塊 -> {dst.name}")


if __name__ == "__main__":
    main()
