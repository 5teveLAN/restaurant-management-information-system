#!/usr/bin/env python3
"""將 LibreOffice 由 Markdown 轉出的 ODT 依「銘傳大學資訊工程學系 專研報告格式規範」套用格式。

用法: python3 apply_format.py test.odt
流程:
  1. LibreOffice 將 Markdown 匯入 Writer（原生支援 Heading 1/2/3、清單、表格、程式碼）
  2. 本腳本修改 styles.xml / content.xml：
     - A4、上下左右邊界 2.54cm
     - 中文字型標楷體、英文字型 Times New Roman
     - 標題 1：18pt 粗體、置中、行高 3 倍（多行 3）
     - 標題 2：16pt 粗體、靠左、行距 1.5
     - 標題 3：14pt 粗體、靠左、行距 1.5
     - 本文：12pt、行距 1.5、前後段距 0
     - 封面/圖說/表說/資料來源/公式 置中對齊
     - 圖說/表說/表格內文字的粗體 span 拆掉，字型一律用標楷體（DFKai-SB）+ Times New Roman
     - 將外部連結圖片嵌入 ODT（Pictures/）
     - 頁尾加入頁碼欄位
"""
import html
import re
import shutil
import struct
import sys
import zipfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from latex_mathml import latex_to_odf_formula  # noqa: E402

FONT_WEST = "Times New Roman"
FONT_CJK = "標楷體"  # 顯示用名稱（font-face 宣告）
# fontconfig 實際註冊的標楷體 family 名（style:font-name-asian 要寫這個，LibreOffice 才找得到；
# 寫「標楷體」時段落樣式（表格內 P* 等）會回退成 Noto Sans Mono CJK）
FONT_CJK_FAMILY = "DFKai-SB"

# A4 版面（patch_styles 設 21cm × 29.7cm、四邊 2.54cm）
PAGE_W_CM, PAGE_H_CM, MARGIN_CM = 21.0, 29.7, 2.54
CONTENT_W_CM = PAGE_W_CM - 2 * MARGIN_CM  # 15.92cm
CONTENT_H_CM = PAGE_H_CM - 2 * MARGIN_CM  # 24.62cm
TABLE_LONG_RATIO = 0.8  # 粗估表高超過版心 80% 就當長表，允許跨頁（並重複表頭列）


def text_props(size=12, bold=False):
    w = "bold" if bold else "normal"
    return (
        f'<style:text-properties style:font-name="{FONT_WEST}" '
        f'fo:font-family="&apos;{FONT_WEST}&apos;" style:font-family-generic="roman" '
        f'style:font-pitch="variable" fo:font-size="{size}pt" fo:font-weight="{w}" '
        f'fo:color="#000000" style:font-name-asian="{FONT_CJK_FAMILY}" '
        f'style:font-family-asian="&apos;{FONT_CJK_FAMILY}&apos;" '
        f'style:font-family-generic-asian="script" style:font-pitch-asian="fixed" '
        f'style:font-size-asian="{size}pt" style:font-weight-asian="{w}" '
        f'style:font-size-complex="{size}pt" style:font-weight-complex="{w}"/>'
    )


def para_props(
    align=None,
    line="150%",
    top="0in",
    bottom="0in",
    keep=False,
    keep_together=False,
    break_before=False,
    indent=None,
):
    a = f' fo:text-align="{align}"' if align else ""
    k = ' fo:keep-with-next="always"' if keep else ""
    t = ' fo:keep-together="always"' if keep_together else ""
    b = ' fo:break-before="page"' if break_before else ""
    i = f' fo:text-indent="{indent}"' if indent is not None else ""
    return (
        f'<style:paragraph-properties{a} fo:margin-top="{top}" '
        f'fo:margin-bottom="{bottom}" style:contextual-spacing="false" '
        f'fo:line-height="{line}"{i}{k}{t}{b}/>'
    )


def set_style(xml, name, family, inner, attrs=""):
    pat = re.compile(
        r'<style:style [^>]*style:name="' + re.escape(name) + r'"[^>]*?(?:/>|>.*?</style:style>)',
        re.S,
    )
    m = pat.search(xml)
    if m:
        old = m.group(0)
        tag = old[: old.index(">") + 1]
        if tag.endswith("/>"):
            tag = tag[:-2] + ">"
        new = tag + inner + "</style:style>"
        return xml[: m.start()] + new + xml[m.end():]
    new = f'<style:style style:name="{name}" style:family="{family}"{attrs}>{inner}</style:style>'
    return xml.replace("</office:styles>", new + "</office:styles>")


def patch_styles(xml, has_front=True):
    """has_front: content.xml 是否有 FrontPageTitle（目錄／圖目錄／表目錄）。
    沒有前置頁時維持舊行為（Standard 頁面樣式就帶頁碼）。"""
    # 1) 字型宣告
    if f'style:name="{FONT_WEST}"' not in xml:
        xml = xml.replace(
            "</office:font-face-decls>",
            f'<style:font-face style:name="{FONT_WEST}" svg:font-family="{FONT_WEST}" '
            'style:font-family-generic="roman" style:font-pitch="variable"/>'
            "</office:font-face-decls>",
        )
    if f'style:name="{FONT_CJK}"' not in xml:
        xml = xml.replace(
            "</office:font-face-decls>",
            f'<style:font-face style:name="{FONT_CJK}" svg:font-family="{FONT_CJK_FAMILY}" '
            'style:font-family-generic="script" style:font-pitch="fixed"/>'
            "</office:font-face-decls>",
        )
    # 本機安裝的標楷體檔案（kaiu.ttf）註冊名稱為「DFKai-SB」而非「標楷體」（中文名未進 fontconfig），
    # 光宣告 style:name="標楷體" 時 LibreOffice 會找不到字型而回退成 Noto。
    # 保留樣式名稱「標楷體」，但字型對應指向真正的 family，PDF 才會嵌入 DFKai-SB。
    xml = xml.replace(
        f'style:name="{FONT_CJK}" svg:font-family="{FONT_CJK}"',
        f'style:name="{FONT_CJK}" svg:font-family="{FONT_CJK_FAMILY}"',
    )
    # 同樣的道理：style:font-name-asian 只認 fontconfig 註冊的 family 名。
    # 寫「標楷體」時，段落樣式（Heading/FigureCaption/TableCaption/Table_20_* …）在文字
    # 直接套用時會回退成 Noto Sans Mono CJK（表格內容更明顯）。
    # 把 styles.xml 裡所有東亞字型名稱「標楷體」改成 DFKai-SB（font-face 宣告除外）。
    xml = xml.replace(
        f'style:font-name-asian="{FONT_CJK}"',
        f'style:font-name-asian="{FONT_CJK_FAMILY}"',
    ).replace(
        f'style:font-family-asian="&apos;{FONT_CJK}&apos;"',
        f'style:font-family-asian="&apos;{FONT_CJK_FAMILY}&apos;"',
    )

    # 2) 版面：A4、邊界 2.54cm
    def fix_page_layout(m):
        tag = m.group(0)
        tag = re.sub(r'fo:page-width="[^"]*"', 'fo:page-width="21cm"', tag)
        tag = re.sub(r'fo:page-height="[^"]*"', 'fo:page-height="29.7cm"', tag)
        for side in ("top", "bottom", "left", "right"):
            tag = re.sub(rf'fo:margin-{side}="[^"]*"', f'fo:margin-{side}="2.54cm"', tag)
        return tag

    xml = re.sub(r"<style:page-layout-properties[^>]*>", fix_page_layout, xml)

    # 3) 頁碼分段（規範：封面不編頁、目錄/圖目錄/表目錄用羅馬數字、內文從 1 起算）
    #    LibreOffice 匯入 Markdown 只會產生一組 page-layout + master-page（Standard）。
    #    這裡複製成三組頁面配置與 master-page：
    #      - Standard   -> MpmCover（無頁尾）
    #      - FrontMaster-> MpmFront（羅馬數字大寫頁碼）
    #      - BodyMaster -> 原 page-layout（阿拉伯數字頁碼）
    #    master-page 由段落樣式的 style:master-page-name 指定（見 patch_styles 尾端與
    #    patch_content 的 FrontPageTitle / FirstChapter）。
    FOOTER_STYLE = (
        "<style:footer-style><style:header-footer-properties "
        'fo:min-height="0.3937in" fo:margin-left="0in" fo:margin-right="0in" '
        'fo:margin-top="0.1965in" style:dynamic-spacing="false"/></style:footer-style>'
    )
    FOOTER = (
        '<style:footer><text:p text:style-name="Footer">'
        '<text:page-number text:select-page="current">1</text:page-number>'
        "</text:p></style:footer>"
    )

    m = re.search(
        r'<style:page-layout style:name="([^"]+)"[^>]*>.*?</style:page-layout>',
        xml,
        re.S,
    )
    base_name = m.group(1)

    def make_layout(name, num_format="1", footer=True):
        lay = m.group(0)
        lay = re.sub(r'style:name="[^"]+"', f'style:name="{name}"', lay, count=1)
        lay = re.sub(
            r"<style:footer-style>.*?</style:footer-style>|<style:footer-style/>",
            "",
            lay,
            flags=re.S,
        )
        lay = re.sub(
            r'style:num-format="[^"]*"',
            f'style:num-format="{num_format}"',
            lay,
            count=1,
        )
        if footer:
            lay = lay.replace(
                "<style:page-layout-properties", FOOTER_STYLE + "<style:page-layout-properties", 1
            )
        return lay

    lay_body = make_layout(base_name, "1", footer=True)
    lay_front = make_layout("MpmFront", "I", footer=True)
    lay_cover = make_layout("MpmCover", "1", footer=False)
    xml = xml.replace(m.group(0), lay_body + lay_front + lay_cover, 1)

    master_re = re.compile(
        r'<style:master-page style:name="[^"]+" style:page-layout-name="[^"]+"[^>]*'
        r"(?:/>|>.*?</style:master-page>)",
        re.S,
    )
    if has_front:
        masters = (
            '<style:master-page style:name="Standard" style:page-layout-name="MpmCover"/>'
            '<style:master-page style:name="FrontMaster" style:page-layout-name="MpmFront">'
            + FOOTER
            + "</style:master-page>"
            '<style:master-page style:name="BodyMaster" style:page-layout-name="'
            + base_name
            + '">'
            + FOOTER
            + "</style:master-page>"
        )
    else:
        # 沒有封面/前置頁的 markdown：維持單一 Standard（內文頁碼）
        masters = (
            '<style:master-page style:name="Standard" style:page-layout-name="'
            + base_name
            + '">'
            + FOOTER
            + "</style:master-page>"
        )
    xml = master_re.sub(lambda _m: masters, xml, count=1)

    # 4) 段落/字元樣式
    #    styles 裡 text_props() 的東亞字型名稱會用 FONT_CJK（標楷體），但 font-name-asian
    #    需要的是 fontconfig 實際註冊的 family 名，所以 text_props 一律輸出 DFKai-SB。
    styles = {
        "Standard": ("paragraph", para_props() + text_props(12)),
        "Text_20_body": (
            "paragraph",
            '<style:paragraph-properties fo:text-align="justify" style:justify-single-word="false" '
            'fo:margin-top="0in" fo:margin-bottom="0in" style:contextual-spacing="false" '
            'fo:line-height="150%" fo:text-indent="0.99cm"/>' + text_props(12),
        ),
        "Heading": ("paragraph", para_props(keep=True) + text_props(18, bold=True)),
        "Heading_20_1": (
            "paragraph",
            para_props(align="center", line="300%", keep=True, break_before=True)
            + text_props(18, bold=True),
        ),
        "Heading_20_2": (
            "paragraph",
            para_props(align="left", keep=True) + text_props(16, bold=True),
        ),
        # 前置頁標題（目錄／圖目錄／表目錄）：置中、新頁開始、順序（第一頁=封面時，下一個章節才分頁）
        "FrontPageTitle": (
            "paragraph",
            para_props(align="center", keep=True, break_before=True) + text_props(16, bold=True),
        ),
        "Heading_20_3": (
            "paragraph",
            para_props(align="left", keep=True) + text_props(14, bold=True),
        ),
        # 標題 4～6（####～######）規範未規定，沿用標題 3 的標楷體/Times New Roman 12pt 粗體
        "Heading_20_4": (
            "paragraph",
            para_props(align="left", keep=True) + text_props(12, bold=True),
        ),
        "Heading_20_5": (
            "paragraph",
            para_props(align="left", keep=True) + text_props(12, bold=True),
        ),
        "Heading_20_6": (
            "paragraph",
            para_props(align="left", keep=True) + text_props(12, bold=True),
        ),
        "Table_20_Heading": (
            "paragraph",
            para_props(align="center", line="100%") + text_props(12),
        ),
        "Table_20_Contents": (
            "paragraph",
            para_props(align="center", line="100%") + text_props(12),
        ),
        # 封面專題名稱（大字）：28pt 粗體置中
        "CoverHeading": (
            "paragraph",
            para_props(align="center", line="150%", keep=True) + text_props(28, bold=True),
        ),
        # 封面課程名（最上方）：18pt 置中
        "CoverCourse": ("paragraph", para_props(align="center") + text_props(18)),
        "CoverTitle": ("paragraph", para_props(align="center") + text_props(20, bold=True)),
        # 封面一般欄位（組員／指導教授）：16pt 置中
        "CoverInfo": ("paragraph", para_props(align="center") + text_props(16)),
        # 封面空白行（全形空白段落，用來留行距／把日期推到頁底）：16pt、1.5 倍行高
        "CoverBlank": ("paragraph", para_props(align="center") + text_props(16)),
        # 封面「專題名稱」列：粗體（備用，目前專題名稱用 CoverHeading 大字）
        "CoverBold": (
            "paragraph",
            para_props(align="center") + text_props(16, bold=True),
        ),
        # 封面「日期」列：粗體＋分散對齊（fo:text-align-last="justify" 讓單行也撐滿版面，
        # 字距平均；LibreOffice 以這組屬性表示「分散對齊」）
        "CoverDate": (
            "paragraph",
            '<style:paragraph-properties fo:text-align="justify" '
            'fo:text-align-last="justify" fo:margin-top="0in" fo:margin-bottom="0in" '
            'style:contextual-spacing="false" fo:line-height="150%"/>'
            + text_props(16, bold=True),
        ),
        # 圖片段落與下一段（圖說）同頁，且段落本身不可被切開
        "FigureHolder": (
            "paragraph",
            para_props(
                align="center", line="100%", bottom="6pt", keep=True, keep_together=True
            )
            + text_props(12),
        ),
        # 圖說/表說：標楷體 12pt、置中、不加粗。
        # 圖說在圖後：靠 FigureHolder 的 keep-with-next 綁住（ODF 沒有 keep-with-previous）。
        # 表說在表前：自己 keep-with-next 綁住下面的表格；兩者都 keep-together 不讓文字自己折頁。
        "FigureCaption": (
            "paragraph",
            para_props(align="center", keep_together=True) + text_props(12),
        ),
        # 圖說後面緊接「註：」/「資料來源」等說明段時，改用 keep-with-next 把三段綁一起
        "FigureCaptionKeep": (
            "paragraph",
            para_props(align="center", keep=True, keep_together=True) + text_props(12),
        ),
        # 標題後的短說明段 + 緊接的圖（如圖 3-23 所示…）：與標題、圖、圖說同頁
        "FigureIntro": (
            "paragraph",
            para_props(align="justify", keep=True, keep_together=True, indent="0.99cm")
            + text_props(12),
        ),
        # 使用案例圖前的粗體小標（`08 會員與優惠管理`）：與下一張圖同頁
        "FigureLabel": (
            "paragraph",
            para_props(align="left", keep=True, keep_together=True) + text_props(12),
        ),
        "TableCaption": (
            "paragraph",
            para_props(align="center", keep=True, keep_together=True) + text_props(12),
        ),
        "SourceNote": (
            "paragraph",
            para_props(align="left", keep_together=True) + text_props(12),
        ),
        "Equation": ("paragraph", para_props(align="center") + text_props(12)),
        "Footer": ("paragraph", para_props(align="center", line="100%") + text_props(12)),
    }
    for name, (family, inner) in styles.items():
        xml = set_style(xml, name, family, inner)

    # Markdown blockquote（`> 註：…` → Quotations 樣式）加不分割，圖說明段不會被切頁
    def keep_quotations(m):
        block = m.group(0)
        if "fo:keep-together" in block:
            return block
        if "<style:paragraph-properties" in block:
            return block.replace(
                "<style:paragraph-properties",
                '<style:paragraph-properties fo:keep-together="always"',
                1,
            )
        return block

    xml = re.sub(
        r'<style:style style:name="Quotations"[^>]*>.*?</style:style>',
        keep_quotations,
        xml,
        count=1,
        flags=re.S,
    )

    # 5) 頁碼分段用的樣式
    #    FrontPageTitle（目錄／圖目錄／表目錄）→ FrontMaster（羅馬數字頁碼）
    xml = re.sub(
        r'(<style:style style:name="FrontPageTitle"[^>]*?)>',
        lambda m: m.group(1)
        + ("" if "style:master-page-name" in m.group(1) else ' style:master-page-name="FrontMaster"')
        + ">",
        xml,
        count=1,
    )
    #    內文第一章（FirstChapter）：切到 BodyMaster，頁碼從 1 重新起算
    #    （style:master-page-name 必須是 style:style 的屬性；style:page-number="1" 在
    #      paragraph-properties，代表此段落所在新頁的頁碼由 1 開始）
    xml = set_style(
        xml,
        "FirstChapter",
        "paragraph",
        '<style:paragraph-properties fo:break-before="page" style:page-number="1"/>',
        attrs=(
            ' style:parent-style-name="Heading_20_1"'
            ' style:master-page-name="BodyMaster"'
        ),
    )
    return xml


def png_size(path):
    """回傳 PNG 的 (寬, 高) 像素；非 PNG 回傳 None。"""
    try:
        with open(path, "rb") as f:
            head = f.read(24)
    except OSError:
        return None
    if head[:8] == b"\x89PNG\r\n\x1a\n":
        return struct.unpack(">II", head[16:24])
    return None


def estimate_table_height_cm(block: str) -> float:
    """粗估 ODT 表格高度（cm）：每欄字數依欄寬估算，乘上列數與行高（12pt、行高 100%）。"""
    ncols = max(1, block.count("<table:table-column"))
    col_w_cm = CONTENT_W_CM / ncols
    chars_per_line = max(4, int(col_w_cm / 0.42))  # 標楷體 12pt 一字約 0.42cm
    total_lines = 0
    nrows = 0
    for rm in re.finditer(
        r"<table:table-row\b[^>]*>(.*?)</table:table-row>", block, re.S
    ):
        nrows += 1
        row_lines = 1
        for cell in re.findall(
            r"<table:table-cell\b[^>]*>(.*?)</table:table-cell>", rm.group(1), re.S
        ):
            lines = 0
            for p in re.findall(r"<text:p\b[^>]*>(.*?)</text:p>", cell, re.S):
                txt = html.unescape(re.sub(r"<[^>]+>", "", p)).strip()
                lines += max(1, (len(txt) + chars_per_line - 1) // chars_per_line)
            row_lines = max(row_lines, lines)
        total_lines += row_lines
    return total_lines * 0.5 + nrows * 0.1


def _math_frame(n: int) -> str:
    """內嵌 Math 公式物件的 draw:frame（Object n 的 content.xml 由 main() 寫入）。
    不寫 svg:width/svg:height，讓 LibreOffice 依公式實際大小自動排版。"""
    return (
        f'<draw:frame draw:name="Formula{n}" text:anchor-type="as-char">'
        f'<draw:object xlink:href="./Object {n}" xlink:type="simple" '
        'xlink:show="embed" xlink:actuate="onLoad"/>'
        "</draw:frame>"
    )


def convert_latex_math(xml, formulas):
    """把 Markdown 的 LaTeX 數學式換成 ODT 內嵌公式物件。

    支援：
      - 區塊公式：整個段落只有 `$$...$$` → Equation 樣式（置中）＋公式物件
      - 行內公式：段落文字裡的 `$...$` 或 `\\(...\\)` → 文字中的公式物件
    formulas 會收集依序新增的 LaTeX 字串（對應 Object 1, Object 2, ...）。
    """

    def new_formula(latex: str) -> str:
        formulas.append(latex)
        return _math_frame(len(formulas))

    # 1) 區塊公式：段落內容（去標籤後）只有 $$...$$
    def display_repl(m):
        inner = m.group(1)
        if "<draw:" in inner or "<table:" in inner:
            return m.group(0)
        plain = html.unescape(re.sub(r"<[^>]+>", "", inner)).strip()
        dm = re.fullmatch(r"\$\$(.+?)\$\$", plain, re.S)
        if not dm:
            return m.group(0)
        return f'<text:p text:style-name="Equation">{new_formula(dm.group(1).strip())}</text:p>'

    xml = re.sub(r"<text:p[^>]*>(.*?)</text:p>", display_repl, xml, flags=re.S)

    # 2) 行內公式：只處理段落中直接出現的文字節點（不動標籤、屬性）
    inline_re = re.compile(
        r"\\\((.+?)\\\)|\$([^$\n]+?)\$",
        re.S,
    )

    def split_text(text: str) -> str:
        if "$" not in text and "\\(" not in text:
            return text
        out, pos = [], 0
        for mm in inline_re.finditer(text):
            latex = mm.group(1) if mm.group(1) is not None else mm.group(2)
            out.append(text[pos:mm.start()])
            out.append(new_formula(latex.strip()))
            pos = mm.end()
        out.append(text[pos:])
        return "".join(out)

    token_re = re.compile(r"(<[^>]+>)|([^<]+)")
    para_re = re.compile(r"(<text:p\b[^>]*>)(.*?)(</text:p>)", re.S)

    def para_inline(m):
        open_tag, inner, close_tag = m.group(1), m.group(2), m.group(3)
        if "$" not in inner and "\\(" not in inner:
            return m.group(0)
        if "<draw:" in inner:
            return m.group(0)
        parts = []
        for tm in token_re.finditer(inner):
            if tm.group(2) is not None:
                parts.append(split_text(tm.group(2)))
            else:
                parts.append(tm.group(0))
        return open_tag + "".join(parts) + close_tag

    xml = para_re.sub(para_inline, xml)
    return xml


def patch_content(xml, image_names, image_sizes=None, formulas=None):
    image_sizes = image_sizes or {}
    if formulas is None:
        formulas = []
    # 1) 圖片改為嵌入路徑（只改真正要嵌入的圖片）
    for href, arc in image_names:
        xml = xml.replace(f'xlink:href="{href}"', f'xlink:href="{arc}"')

    # 2) 圖片所在段落置中
    xml = re.sub(
        r'<text:p text:style-name="Text_20_body">(\s*)<draw:frame',
        r'<text:p text:style-name="FigureHolder">\1<draw:frame',
        xml,
    )

    # 2b) 調整圖片尺寸：
    #     - 一般圖片：只在超過內容區寬度（21cm - 2*2.54cm = 15.92cm）時等比例縮小
    #     - mermaid_*.png：依實際像素比例放大/縮小到可用版面範圍內
    #       （LibreOffice 匯入會把圖片最大邊壓到 250pt，導致圖表過小）
    max_w_in = CONTENT_W_CM / 2.54
    # 圖片高度上限 = 版心高（A4 29.7cm − 上下邊界 5.08cm = 24.62cm）
    #               − 圖說（12pt、1.5 倍行高，保留兩行）− 圖片段落下緣 6pt
    #               − 4.8cm 安全量（圖前小標、標題、圖後註最多 4 行、頁尾頁碼佔用高度與行框容許誤差）
    # 這樣「圖 + 圖說」一定放得進同一頁，不會被迫分頁。
    caption_line_cm = 12 * 1.5 / 72 * 2.54
    max_h_in = (CONTENT_H_CM - 2 * caption_line_cm - 6 / 72 * 2.54 - 4.8) / 2.54

    def fit_frame(m):
        frame = m.group(0)
        href = re.search(r'xlink:href="Pictures/([^"]+)"', frame)
        img = href.group(1) if href else None
        w = re.search(r'svg:width="([0-9.]+)in"', frame)
        h = re.search(r'svg:height="([0-9.]+)in"', frame)
        if not w or not h:
            return frame
        wv, hv = float(w.group(1)), float(h.group(1))
        if img and img.startswith("mermaid_") and image_sizes.get(img):
            pw, ph = image_sizes[img]
            aspect = pw / ph
            tw, th = max_w_in, max_w_in / aspect
            if th > max_h_in:
                th = max_h_in
                tw = max_h_in * aspect
            frame = frame.replace(w.group(0), f'svg:width="{tw:.3f}in"')
            frame = frame.replace(h.group(0), f'svg:height="{th:.3f}in"')
        elif wv > max_w_in:
            ratio = max_w_in / wv
            frame = frame.replace(w.group(0), f'svg:width="{max_w_in:.3f}in"')
            frame = frame.replace(h.group(0), f'svg:height="{hv * ratio:.3f}in"')
        return frame

    xml = re.sub(r"<draw:frame [^>]*>.*?</draw:frame>", fit_frame, xml, flags=re.S)

    # 3) 表格置中
    xml = xml.replace('table:align="margins"', 'table:align="center"')

    # 3a) 表格跨頁規則（Writer 原生屬性，讓 Writer 自己換頁）：
    #     - 短表：style:may-break-between-rows="false" → 整張表不跨頁，放不下就整塊移到下一頁
    #     - 長表：允許跨頁（true），並確保第一列包在 <table:table-header-rows> → 每頁重複表頭
    #     （表說 TableCaption 已在 styles 設 keep-with-next，會跟著表格同頁）
    table_break = {}  # table style name -> "true"/"false"

    def mark_table_breaks(m):
        block = m.group(0)
        sm = re.search(r'table:style-name="([^"]+)"', block)
        if not sm:
            return block
        long_table = (
            estimate_table_height_cm(block) > TABLE_LONG_RATIO * CONTENT_H_CM
        )
        if long_table and "table:table-header-rows" not in block:
            # 保底：Markdown 匯入若沒把表頭包起來，這裡手動包第一列
            block = re.sub(
                r"(<table:table-row\b.*?</table:table-row>)",
                r"<table:table-header-rows>\1</table:table-header-rows>",
                block,
                count=1,
                flags=re.S,
            )
        # 單一列不可被切一半：每一列都套「整列不分割」的列樣式
        block = re.sub(
            r"<table:table-row(?![^>]*table:style-name)",
            '<table:table-row table:style-name="TableRowKeep"',
            block,
        )
        table_break[sm.group(1)] = "true" if long_table else "false"
        return block

    xml = re.sub(
        r"<table:table\b.*?</table:table>", mark_table_breaks, xml, flags=re.S
    )

    def make_set_table_break(val):
        def set_table_break(m):
            block = m.group(0)
            if re.search(r'style:may-break-between-rows="[^"]*"', block):
                return re.sub(
                    r'style:may-break-between-rows="[^"]*"',
                    f'style:may-break-between-rows="{val}"',
                    block,
                    count=1,
                )
            if "<style:table-properties" in block:
                return block.replace(
                    "<style:table-properties",
                    f'<style:table-properties style:may-break-between-rows="{val}"',
                    1,
                )
            return block

        return set_table_break

    for style_name, val in table_break.items():
        xml = re.sub(
            r'<style:style (?=[^>]*style:name="'
            + re.escape(style_name)
            + r'")(?=[^>]*style:family="table")[^>]*>.*?</style:style>',
            make_set_table_break(val),
            xml,
            count=1,
            flags=re.S,
        )
    # 表格列樣式：fo:keep-together="always"（Writer：列不可跨頁切斷）
    if table_break and 'style:name="TableRowKeep"' not in xml:
        xml = xml.replace(
            "<office:automatic-styles>",
            "<office:automatic-styles>"
            '<style:style style:name="TableRowKeep" style:family="table-row">'
            '<style:table-row-properties fo:keep-together="always"/>'
            "</style:style>",
            1,
        )

    # 3b) 表格內文字置中、標楷體 12pt。
    #     LibreOffice 產出的自動段落樣式：表頭 P2x（parent = Table_20_Heading）、
    #     內容 P2x（parent = Table_20_Contents）。原本是把它們「清空」讓文字繼承父樣式，
    #     但清空後 LibreOffice 反而用預設 CJK 字型（Noto Sans Mono CJK）排字，
    #     表格內文字就不是標楷體。這裡直接寫死段落置中＋Times New Roman/標楷體 12pt。
    def fix_table_cell_style(m):
        name, parent = m.group(1), m.group(2)
        # 表格內段落的字型：style:font-name-asian 直接寫 Times New Roman 以外的中文 family——
        # 用 font-face 宣告的名稱「標楷體」時，LibreOffice 對表格內段落會回退成 Noto Sans Mono CJK
        # （段落樣式覆蓋父樣式，繼承失效），所以這裡寫 fontconfig 的 family 名 DFKai-SB。
        return (
            f'<style:style style:name="{name}" style:family="paragraph" '
            f'style:parent-style-name="{parent}">'
            '<style:paragraph-properties fo:text-align="center" '
            'fo:margin-top="0in" fo:margin-bottom="0in" '
            'style:contextual-spacing="false" fo:line-height="100%"/>'
            + text_props(12)
            # 表格內 P* 樣式要寫 fontconfig 實際註冊的 family 名（DFKai-SB）；
            # 寫 font-face 名稱「標楷體」時 LibreOffice 會回退成 Noto Sans Mono CJK
            .replace(f'style:font-name-asian="{FONT_CJK}"', f'style:font-name-asian="{FONT_CJK_FAMILY}"')
            .replace(
                f'style:font-family-asian="&apos;{FONT_CJK}&apos;"',
                f'style:font-family-asian="&apos;{FONT_CJK_FAMILY}&apos;"',
            )
            + "</style:style>"
        )

    xml = re.sub(
        r'<style:style style:name="(P\d+)" style:family="paragraph" '
        r'style:parent-style-name="(Table_20_Contents|Table_20_Heading)"[^>]*>.*?</style:style>',
        fix_table_cell_style,
        xml,
        flags=re.S,
    )

    # 3c) 前置頁標題：目錄／圖目錄／表目錄（render_mermaid.py 依 front matter 產生的 `# 目錄` 等）
    #     改用 FrontPageTitle（置中、新頁開始、FrontMaster 頁樣式）。
    #     注意要用 <text:p> 而非 <text:h>：ODF 的 <text:h> 若沒有 text:outline-level，
    #     LibreOffice 會當成「大綱層級 1」，目錄索引就會把「目錄」本身也收進去。
    #     索引內容由 insert_indexes.py（UNO）插入，md 裡只留標題。
    def front_title(m):
        return f'<text:p text:style-name="FrontPageTitle">{m.group(1)}</text:p>'

    xml = re.sub(
        r'<text:h text:style-name="Heading_20_\d+"[^>]*text:outline-level="\d+"[^>]*>'
        r'(目錄|圖目錄|表目錄)</text:h>',
        front_title,
        xml,
    )

    # 4) 封面（題目：第一個 Heading 1 標題；其後到第一個前置頁標題之前的段落＝封面資訊）
    #    render_mermaid.py 依 YAML front matter 產生「# 題目」和「**分類：**…」：
    #      題目   -> CoverHeading（20pt 粗體置中、不納入章節大綱、Standard 頁樣式＝無頁碼）
    #      分類   -> CoverInfo（14pt 置中）
    #    原本手打的封面（第一個 Heading 1 之後、第一個章標題「一、」之前的段落）也相容。
    # 4a) 封面區（第一個「FrontPageTitle」之前）：
    #     - Heading 1 -> CoverHeading（專題名稱大字，<text:p> 不進大綱）
    #     - Heading 2 -> CoverCourse（課程名，<text:p> 不進大綱）
    #     - 一般段落   -> CoverInfo（4e 再依內容換成 CoverBlank／CoverDate 等）
    first_front = xml.find('<text:p text:style-name="FrontPageTitle"')
    if first_front > 0:
        cover_part = xml[:first_front]
        cover_part = cover_part.replace(
            'text:style-name="Text_20_body"', 'text:style-name="CoverInfo"'
        )
        cover_part = re.sub(
            r'<text:h text:style-name="Heading_20_1"[^>]*>([^<]*)</text:h>',
            r'<text:p text:style-name="CoverHeading">\1</text:p>',
            cover_part,
        )
        cover_part = re.sub(
            r'<text:h text:style-name="Heading_20_2"[^>]*>([^<]*)</text:h>',
            r'<text:p text:style-name="CoverCourse">\1</text:p>',
            cover_part,
        )
        # 封面日期（無標籤，md 用 `### 日期`）：CoverDate（粗體＋分散對齊）
        cover_part = re.sub(
            r'<text:h text:style-name="Heading_20_3"[^>]*>([^<]*)</text:h>',
            r'<text:p text:style-name="CoverDate">\1</text:p>',
            cover_part,
        )
        xml = cover_part + xml[first_front:]

    # 4a-2) 內文第一章：最後一個前置頁標題之後的第一個 Heading 1 改用 FirstChapter
    #        （切換 BodyMaster 頁樣式、阿拉伯頁碼從 1 重新起算）
    front_matches = list(
        re.finditer(
            r'<text:p text:style-name="FrontPageTitle">(?:目錄|圖目錄|表目錄)</text:p>',
            xml,
        )
    )
    if front_matches:
        pos = front_matches[-1].end()
        head = re.search(r'<text:h text:style-name="Heading_20_1"', xml[pos:])
        if head:
            start, end = pos + head.start(), pos + head.end()
            xml = xml[:start] + '<text:h text:style-name="FirstChapter"' + xml[end:]

    # 4b) 殘留的 Markdown 粗體
    #     LibreOffice 匯入時有些 ** 沒被吃掉，原樣留在文字裡（例：**調查目的**<line-break/>）。
    #     這些 ** 會把該段落（左右對齊）拉出異常字距，甚至被當成字元原樣顯示。
    #     做法：把段落裡的 **X** 改回粗體 span（style Bold），其餘單獨的 ** 直接移除。
    if 'style:name="Bold"' not in xml:
        xml = xml.replace(
            "<office:automatic-styles>",
            '<office:automatic-styles><style:style style:name="Bold" style:family="text">'
            '<style:text-properties fo:font-weight="bold"/></style:style>',
            1,
        )

    def fix_bold(m):
        s = m.group(0)
        if "**" not in s:
            return s
        # **X** → 粗體 span（X 不可含 < 或 *）
        s = re.sub(
            r"\*\*([^*<]+)\*\*", r'<text:span text:style-name="Bold">\1</text:span>', s
        )
        # 跨 span 的粗體：**A<text:span ...>B</text:span>C** → 移除 **（保留內層粗體）
        if "**" in s:
            s = s.replace("**", "")
        return s

    xml = re.sub(r"<text:p [^>]*>.*?</text:p>", fix_bold, xml, flags=re.S)

    # 4c) 只有小標題一行（含粗體 span）+ 換行的段落：例如「調查目的」+ 換行 + 說明。
    #     這種段落若套左右對齊（justify），標題那行文字會被拉開到整行寬度（字距異常）。
    #     將這種段落改用「靠左對齊」的自定義段落樣式（保留粗體）。
    if 'style:name="LeftNoJustify"' not in xml:
        xml = xml.replace(
            "<office:automatic-styles>",
            "<office:automatic-styles>"
            '<style:style style:name="LeftNoJustify" style:family="paragraph" '
            'style:parent-style-name="Text_20_body">'
            '<style:paragraph-properties fo:text-align="left" '
            'style:justify-single-word="false" fo:text-indent="0in"/></style:style>',
            1,
        )

    def left_if_bold_heading(m):
        s = m.group(0)
        if re.search(
            r'<text:span text:style-name="(?:Bold|T\d+)">[^<]+</text:span><text:line-break/>',
            s,
        ):
            s = s.replace(
                'text:style-name="Text_20_body"', 'text:style-name="LeftNoJustify"', 1
            )
            # 首行若是粗體小標題，加兩個半形空格縮排，讓它和下方內文有所區隔
            s = re.sub(
                r'(<text:p text:style-name="LeftNoJustify">)(<text:span text:style-name="(?:Bold|T\d+)">)',
                r'\1<text:s/><text:s/>\2',
                s,
                count=1,
            )
            return s
        return s

    xml = re.sub(
        r'<text:p text:style-name="Text_20_body">.*?</text:p>',
        left_if_bold_heading,
        xml,
        flags=re.S,
    )

    # 4d) Markdown 粗體 span（LibreOffice 匯入成只有 fo:font-weight="bold"、沒有字型的 T* 樣式）：
    #     LibreOffice 對這種 span 會改用預設的 CJK 字型（Noto Sans Mono CJK）排字，
    #     而不是段落樣式指定的標楷體。修正：把它們改成 Bold（完整標楷體／Times New Roman 12pt
    #     粗體設定），保留粗體、不會落到 Noto。內文粗體（**風險情境**、清單開頭標籤等）才不會消失。
    if 'style:name="Bold"' not in xml:
        xml = xml.replace(
            "<office:automatic-styles>",
            "<office:automatic-styles>"
            '<style:style style:name="Bold" style:family="text">'
            + text_props(12, bold=True)
            + "</style:style>",
            1,
        )
    else:
        xml = re.sub(
            r'(<style:style style:name="Bold" style:family="text">).*?(</style:style>)',
            lambda m: m.group(1) + text_props(12, bold=True) + m.group(2),
            xml,
            count=1,
            flags=re.S,
        )

    bold_span_styles = re.findall(
        r'<style:style style:name="(T\d+)" style:family="text">'
        r'<style:text-properties fo:font-weight="bold"/></style:style>',
        xml,
    )
    for name in bold_span_styles:
        xml = xml.replace(
            f'<text:span text:style-name="{name}">',
            '<text:span text:style-name="Bold">',
        )

    # 4e) 封面欄位：從 front matter 產生、內含粗體的「專題名稱／日期」列
    #     專題名稱 → CoverBold（14pt 粗體置中）
    #     日期     → CoverDate（14pt 粗體＋分散對齊，字距平均）
    #     其餘封面欄位維持 CoverInfo（14pt 置中）
    front_pos = xml.find('<text:p text:style-name="FrontPageTitle"')
    if front_pos > 0:

        def cover_field(m):
            inner = m.group(1)
            plain = re.sub(r"<[^>]+>", "", inner).strip()
            # Markdown **X** 轉成的粗體 span（Bold/T1）拆掉，粗體與字級統一由段落樣式控制
            # （否則 span 內寫死的 12pt 會讓「專題名稱：」「日期：」標籤比後面的值小一號）
            inner = re.sub(r"</?text:span[^>]*>", "", inner)
            if plain.startswith("專題名稱"):
                style = "CoverBold"
            elif plain.startswith("日期"):
                style = "CoverDate"
            elif plain in ("", "　", "\u00a0"):
                # 空白行（render_mermaid 產生的全形空白段落）
                style = "CoverBlank"
            else:
                style = "CoverInfo"
            return f'<text:p text:style-name="{style}">{inner}</text:p>'

        cover = xml[:front_pos]
        cover = re.sub(
            r'<text:p text:style-name="CoverInfo">(.*?)</text:p>',
            cover_field,
            cover,
            flags=re.S,
        )
        xml = cover + xml[front_pos:]

    # 5) 圖說、表說、資料來源、公式
    #    Markdown 寫 `**圖 2-1　系統環境圖**` / `**表 3-6　使用案例清單**`（粗體＋編號），
    #    LibreOffice 匯入後是 `<text:p ...><text:span text:style-name="T1">圖 2-1　...</text:span></text:p>`
    #    （或上一步 fix_bold 改成的 Bold span），要把樣式換成 FigureCaption / TableCaption。
    def caption_para(kind: str):
        def repl(m):
            style = "FigureCaption" if kind == "圖" else "TableCaption"
            # 圖說／表說不加粗：Markdown 的 `**圖 X-Y ...**` 只是辨識用，粗體 span 拆掉
            inner = re.sub(r"</?text:span[^>]*>", "", m.group(1))
            return f'<text:p text:style-name="{style}">{inner}</text:p>'

        return repl

    for kind in ("圖", "表"):
        inner = (
            rf'((?:<text:span text:style-name="(?:T\d+|Bold)">)?'
            rf'{kind}\s*[0-9A-Z]+-[0-9]+[^<]*(?:</text:span>)?)'
        )
        xml = re.sub(
            rf'<text:p text:style-name="Text_20_body">{inner}</text:p>',
            caption_para(kind),
            xml,
        )
    xml = re.sub(
        r'<text:p text:style-name="Text_20_body">(資料來源[^<]*)</text:p>',
        r'<text:p text:style-name="SourceNote">\1</text:p>',
        xml,
    )
    # 圖說後緊接 Quotations（`> 註：…`）→ 圖說改用 FigureCaptionKeep，圖＋圖說＋註同一頁
    # （用 (?!</text:p>) 確保只比對緊接下一段，不會跨過其他段落誤配）
    xml = re.sub(
        r'(<text:p text:style-name=")FigureCaption(">(?:(?!</text:p>).)*?</text:p>\s*<text:p text:style-name="Quotations")',
        r'\1FigureCaptionKeep\2',
        xml,
        flags=re.S,
    )
    # 標題後緊接的說明段、且後面就是圖 → FigureIntro，串成「標題→說明段→圖→圖說」同一頁
    def intro_repl(m):
        return f'{m.group(1)}<text:p text:style-name="FigureIntro">{m.group(2)}</text:p>{m.group(3)}'

    xml = re.sub(
        r'(<text:h text:style-name="Heading_20_[3-6]"[^>]*>.*?</text:h>\s*)'
        r'<text:p text:style-name="Text_20_body">((?:(?!</text:p>).)*?)</text:p>'
        r'(\s*<text:p text:style-name="FigureHolder")',
        intro_repl,
        xml,
        flags=re.S,
    )
    # 圖前的兩碼粗體小標（`08 會員與優惠管理`）→ FigureLabel，與下一張圖同頁
    # 粗體小標可能是任意段落樣式（P5／P36 等）且字被包在 span 裡，不能只比 Text_20_body。
    xml = re.sub(
        r'<text:p text:style-name="[^"]+">\s*(?:<text:span[^>]*>)?([0-9]{2} [^<]+?)(?:</text:span>)?\s*</text:p>(\s*<text:p[^>]*text:style-name="FigureHolder")',
        r'<text:p text:style-name="FigureLabel">\1</text:p>\2',
        xml,
    )
    xml = re.sub(
        r'<text:p text:style-name="Text_20_body">([^<]*（式\s*\d+-\d+）)</text:p>',
        r'<text:p text:style-name="Equation">\1</text:p>',
        xml,
    )

    # 5b) 首行縮排只套在一般本文段落（Text_20_body）：
    #     - 清單段落（P* + list-style-name，parent 是 Text_20_body）覆寫成不縮排
    #     - 整段只有一個粗體 span 的粗體小標（例：**風險情境**、**主管**）改用 LeftNoJustify（靠左、不縮排）
    def list_no_indent(m):
        s = m.group(0)
        if "list-style-name" not in s:
            return s
        if s.endswith("/>"):
            return s[:-2] + '><style:paragraph-properties fo:text-indent="0in"/></style:style>'
        if "<style:paragraph-properties" in s:
            return s.replace(
                "<style:paragraph-properties",
                '<style:paragraph-properties fo:text-indent="0in"',
                1,
            )
        return s.replace(
            "</style:style>",
            '<style:paragraph-properties fo:text-indent="0in"/></style:style>',
        )

    xml = re.sub(
        r'<style:style style:name="P\d+"[^>]*?(?:/>|>.*?</style:style>)',
        list_no_indent,
        xml,
        flags=re.S,
    )
    xml = re.sub(
        r'<text:p text:style-name="Text_20_body">'
        r'<text:span text:style-name="Bold">[^<]+</text:span></text:p>',
        lambda m: m.group(0).replace(
            'text:style-name="Text_20_body"', 'text:style-name="LeftNoJustify"', 1
        ),
        xml,
    )
    # 上面的粗體小標轉換可能改掉段落樣式，最後再套一次 FigureLabel，
    # 確保使用案例圖的小標（01～09）都以 keep-with-next 綁住下一張圖。
    xml = re.sub(
        r'<text:p text:style-name="[^"]+">\s*(?:<text:span[^>]*>)?([0-9]{2} [^<]+?)(?:</text:span>)?\s*</text:p>(\s*<text:p[^>]*text:style-name="FigureHolder")',
        r'<text:p text:style-name="FigureLabel">\1</text:p>\2',
        xml,
    )

    # 6) LaTeX 數學式 → 內嵌公式物件（MathML）
    xml = convert_latex_math(xml, formulas)
    # 去掉文末多餘的空段落（Markdown 匯入留下的），否則圖表佔滿最後一頁時會多印一頁空白
    xml = re.sub(
        r'(?:<text:p\b[^>]*/>|<text:p\b[^>]*>(?:\s|<text:soft-page-break/>)*</text:p>)+(?=</office:text>)',
        "",
        xml,
    )
    return xml


def main():
    if len(sys.argv) < 2:
        print(__doc__)
        sys.exit(1)
    path = Path(sys.argv[1]).resolve()
    src_dir = path.parent

    with zipfile.ZipFile(path) as zin:
        entries = {n: zin.read(n) for n in zin.namelist()}

    styles = entries["styles.xml"].decode("utf-8")
    content = entries["content.xml"].decode("utf-8")

    # 將 content.xml 外部連結的圖片打包進 Pictures/
    # 注意：LibreOffice 的 Markdown 匯入可能把某些語法（如腳註 [^1]: ...）誤判成圖片連結，
    # 因此只嵌入「確實存在且為圖片副檔名」的檔案，其餘保留原連結並警告。
    media_types = {
        ".png": "image/png",
        ".jpg": "image/jpeg",
        ".jpeg": "image/jpeg",
        ".gif": "image/gif",
        ".bmp": "image/bmp",
        ".svg": "image/svg+xml",
        ".webp": "image/webp",
    }
    image_names = []
    image_paths = {}
    for href in sorted(set(re.findall(r'xlink:href="([^"]+)"', content))):
        # 只處理相對路徑（LibreOffice 所轉換的外部圖片連結）
        if href.startswith(("http:", "https:", "file:", "data:", "/")):
            continue
        # LibreOffice 已嵌入的圖片（Pictures/...）不用再處理
        if href.startswith("Pictures/"):
            continue
        # LibreOffice 匯入 Markdown 時，圖片 href 會是相對 odt 目錄的路徑：
        #  - 同目錄圖片：![](...) -> "../檔名"
        #  - 子目錄圖片：![](報告轉檔/mermaid/x.png) -> "../報告轉檔/mermaid/x.png"
        # LibreOffice 匯入時，圖片連結相對於「匯入的 md 檔案所在目錄」。
        # build.sh 的 md 與 rendered md/odt 都在 md 同目錄，所以 src_dir 就是 md 目錄。
        p = (src_dir / href).resolve()
        if not p.is_file():
            # 次要路徑：直接以 報告轉檔/mermaid/<檔名> 找
            # （md 放在子目錄時 href 會多出幾層 ../，resolve 會指到不存在的位置，
            #   例如 3 系統分析與設計/3.3-activity-diagrams/ 底下就是 ../../../報告轉檔/...）
            for cand in (
                src_dir / "報告轉檔" / "mermaid" / Path(href).name,
                Path(__file__).resolve().parent / "mermaid" / Path(href).name,
            ):
                if cand.is_file():
                    p = cand
                    break
        if p.is_file() and p.suffix.lower() in media_types:
            # 在 Pictures/ 內放扁平檔名（LibreOffice 早期匯入會產生 ../x.png，這裡統一）
            arc = f"Pictures/{p.name}"
            entries[arc] = p.read_bytes()
            image_names.append((href, arc))
            image_paths[arc] = p
        else:
            print(
                f'warning: xlink:href="{href}" 不是存在於 {src_dir} 的圖片檔，'
                "無法嵌入，維持原連結（LibreOffice 匯入不支援此語法？）",
                file=sys.stderr,
            )
    if image_names:
        manifest = entries["META-INF/manifest.xml"].decode("utf-8")
        for _href, arc in image_names:
            entry = (
                f'<manifest:file-entry manifest:full-path="{arc}" '
                f'manifest:media-type="{media_types[Path(arc).suffix.lower()]}"/>'
            )
            if entry not in manifest:
                manifest = manifest.replace(
                    "</manifest:manifest>", entry + "</manifest:manifest>"
                )
        entries["META-INF/manifest.xml"] = manifest.encode("utf-8")

    # fit_frame 用 xlink:href="Pictures/檔名" 取出「檔名」（不含 Pictures/）查表；
    # 路徑也要用實際嵌入的檔案（上面的 fallback 才找得到 報告轉檔/mermaid/）
    image_sizes = {Path(arc).name: png_size(path) for arc, path in image_paths.items()}
    formulas = []
    content = patch_content(content, image_names, image_sizes, formulas)
    if formulas:
        manifest = entries["META-INF/manifest.xml"].decode("utf-8")
        for idx, latex in enumerate(formulas, start=1):
            obj_dir = f"Object {idx}"
            entries[f"{obj_dir}/content.xml"] = latex_to_odf_formula(latex).encode("utf-8")
            # 公式內的文字（\text{中文}）要用標楷體量寬度，否則 LibreOffice Math 會用
            # Liberation Serif 的度量排中文，字會重疊。範本取自 LibreOffice 產生的公式 settings。
            settings_path = Path(__file__).resolve().parent / "formula-settings.xml"
            if settings_path.is_file():
                fset = settings_path.read_text(encoding="utf-8")
            else:
                fset = (
                    '<?xml version="1.0" encoding="UTF-8"?>'
                    '<office:document-settings xmlns:config="urn:oasis:names:tc:opendocument:xmlns:config:1.0" '
                    'xmlns:office="urn:oasis:names:tc:opendocument:xmlns:office:1.0" office:version="1.4">'
                    '<office:settings><config:config-item-set config:name="ooo:configuration-settings">'
                    f'<config:config-item config:name="FontNameText" config:type="string">{FONT_CJK_FAMILY}</config:config-item>'
                    '<config:config-item config:name="BaseFontHeight" config:type="short">12</config:config-item>'
                    '<config:config-item config:name="SyntaxVersion" config:type="short">5</config:config-item>'
                    "</config:config-item-set></office:settings></office:document-settings>"
                )
            fset = re.sub(
                r'(<config:config-item config:name="FontNameText" config:type="string">)[^<]*(</config:config-item>)',
                lambda m: m.group(1) + FONT_CJK_FAMILY + m.group(2),
                fset,
            )
            entries[f"{obj_dir}/settings.xml"] = fset.encode("utf-8")
            for full, media in (
                (f"{obj_dir}/", "application/vnd.oasis.opendocument.formula"),
                (f"{obj_dir}/content.xml", "text/xml"),
                (f"{obj_dir}/settings.xml", "text/xml"),
            ):
                entry = (
                    f'<manifest:file-entry manifest:full-path="{full}" '
                    f'manifest:media-type="{media}"/>'
                )
                if entry not in manifest:
                    manifest = manifest.replace(
                        "</manifest:manifest>", entry + "</manifest:manifest>"
                    )
        entries["META-INF/manifest.xml"] = manifest.encode("utf-8")
    # patch_content 會把「# 目錄／# 圖目錄／# 表目錄」標題改成 FrontPageTitle 段落，
    # 要 patch 完再判斷有沒有前置頁（決定頁碼分段要用幾組 master-page）
    has_front = 'text:style-name="FrontPageTitle"' in content
    entries["styles.xml"] = patch_styles(styles, has_front=has_front).encode("utf-8")
    # content.xml 也要有「標楷體 -> DFKai-SB」的 font-face，讓頁首/頁尾等在 content.xml
    # 定義的樣式也能套到標楷體（LibreOffice 只看檔內有宣告的 font-face）。
    content = re.sub(
        r'<office:font-face-decls>(.*?)</office:font-face-decls>',
        lambda m: (
            f'<office:font-face-decls>{m.group(1)}'
            f'<style:font-face style:name="{FONT_CJK}" svg:font-family="{FONT_CJK_FAMILY}" '
            'style:font-family-generic="script" style:font-pitch="fixed"/>'
            "</office:font-face-decls>"
        )
        if f'style:name="{FONT_CJK}"' not in m.group(1)
        else m.group(0),
        content,
        count=1,
        flags=re.S,
    )
    # content.xml 內若有段落/字元樣式直接寫 style:font-name-asian="標楷體"（font-face 名稱），
    # LibreOffice 排字時會回退成 Noto Sans Mono CJK；改成 fontconfig 的 family 名 DFKai-SB。
    content = content.replace(
        f'style:font-name-asian="{FONT_CJK}"', f'style:font-name-asian="{FONT_CJK_FAMILY}"'
    ).replace(
        f'style:font-family-asian="&apos;{FONT_CJK}&apos;"',
        f'style:font-family-asian="&apos;{FONT_CJK_FAMILY}&apos;"',
    )
    entries["content.xml"] = content.encode("utf-8")

    tmp = path.with_suffix(".odt.tmp")
    with zipfile.ZipFile(tmp, "w") as zout:
        zout.writestr(
            zipfile.ZipInfo("mimetype"), entries.pop("mimetype"), zipfile.ZIP_STORED
        )
        for name, data in entries.items():
            zout.writestr(name, data, zipfile.ZIP_DEFLATED)
    shutil.move(tmp, path)
    print(f"patched: {path}")


if __name__ == "__main__":
    main()
