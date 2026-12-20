#!/usr/bin/env python3
"""把 mermaid flowchart 畫成「雙泳道直式活動圖」。

版型 = E16 原圖那套 UML 活動圖（標題 → 外框 → 泳道標題列＋分隔線 → 兩欄直式流程 →
直角折線箭頭），配色與字型沿用 mermaid default theme，所以和其他 mermaid 圖放在一起很搭。

用法:
  1) 在 ```mermaid 區塊第一行加 `%% swimlane`（可附 title），render_mermaid.py 會改走這支：
         ```mermaid
         %% swimlane title: E16 | SD-1 查詢訂單 | 活動圖
         flowchart LR
             subgraph 員工["員工"]
                 direction TB
                 S(("●")) --> A("輸入訂單編號")
             end
             subgraph 系統["系統"]
                 direction TB
                 B("查詢指定訂單並取得訂單資料") --> E(("◉"))
             end
             A --> B
         ```
  2) 單獨執行: python3 render_swimlane.py diagram.mmd out.png [--scale 2]

規則:
  - subgraph → 一條泳道（直的欄），標題列在框內最上方，泳道之間用直線分隔。
  - 節點形狀: `("…")` / `["…"]` → 圓角矩形動作；`{"…"}` → 決策菱形；
    `(("●"))` → 起始點；`(("◉"))` → 結束點；`(("◇"))` → 合併菱形。
  - 跨泳道的邊可以寫節點對節點（`A --> B`）或泳道對泳道（`員工 --> 系統`，
    等於「來源泳道最後一個節點 → 目標泳道第一個節點」）。
  - 分層用全部邊做最長路徑：同一層的節點擺同一條水平線，每條泳道內置中對齊；
    跨泳道/同層不同欄走直角折線，同一欄走直線。
  - 樣式（mermaid default theme）: 節點 #ECECFF / #9370DB、泳道 #ffffde / #aaaa33、
    線與文字 #333333、字型 標楷體 → Times New Roman → Noto Serif CJK TC。
"""
from __future__ import annotations

import html
import json
import re
import shutil
import subprocess
import sys
import tempfile
from dataclasses import dataclass, field
from pathlib import Path

ROOT = Path(__file__).resolve().parent
PUPPETEER_CONFIG = ROOT / "tools" / "puppeteer-config.json"

# ---------------------------------------------------------------- 風格（mermaid default theme）
NODE_FILL = "#ECECFF"
NODE_STROKE = "#9370DB"
LANE_FILL = "#ffffde"
LANE_STROKE = "#aaaa33"
LINE_COLOR = "#333333"
TEXT_COLOR = "#333333"
FONT_FAMILY = "'標楷體', 'Times New Roman', 'Noto Serif CJK TC', serif"

# ---------------------------------------------------------------- 版型常數（px；比例照原圖 2280 寬）
TITLE_FONT = 50          # 圖上方大標題
FONT_SIZE = 46           # 節點/泳道標題字級
LINE_H = 54              # 節點內行高
PAD_X = 47               # 節點左右內距
PAD_Y = 30               # 節點上下內距
MAX_TEXT_W = 620         # 單行文字超過就自動換行
MIN_NODE_W = 240
NODE_RX = 26             # 圓角矩形圓角半徑
LANE_PAD = 90            # 泳道左右留白
MIN_LANE_W = 320
# 兩條泳道時的預設寬度：照原圖的固定切法（外框 58..2222、分隔線在 710）
DEFAULT_LANE_WIDTHS = (652, 1512)
BRANCH_GAP = 70          # 同列同泳道並排節點的間距
ROW_GAP = 88             # 列與列之間的垂直距離
TOP_PAD = 60             # 標題列底 → 第一列
BOTTOM_PAD = 70          # 最後一列 → 外框底
HEADER_H = 110           # 泳道標題列高度
MARGIN = 58              # 外框到畫布邊界
FRAME_STROKE = 4
NODE_STROKE_W = 3
EDGE_STROKE_W = 3
ARROW_LEN = 22
ARROW_HALF = 11
TITLE_BAND = 170         # 有標題時外框上緣 y
START_D = 50
END_D = 54
MERGE_W, MERGE_H = 84, 56


# ---------------------------------------------------------------- 文字量測
_FONT_CANDIDATES = (
    "/usr/local/share/fonts/k/kaiu.ttf",  # 本機標楷體（DFKai-SB）
    "/usr/share/fonts/opentype/noto/NotoSerifCJK-Regular.ttc",
)
_font_cache: dict = {}


def _pil_font(size: int):
    """PIL 字型（量文字寬度用）；沒裝 PIL/字型時回傳 None。"""
    if size in _font_cache:
        return _font_cache[size]
    font = None
    try:
        from PIL import ImageFont

        for p in _FONT_CANDIDATES:
            try:
                font = ImageFont.truetype(p, size)
                break
            except OSError:
                continue
    except ImportError:  # pragma: no cover
        font = None
    _font_cache[size] = font
    return font


def text_width(s: str, size: int = FONT_SIZE) -> float:
    font = _pil_font(size)
    if font is not None:
        return float(font.getlength(s))
    # 沒有 PIL 時粗略估算：CJK 全形 1em，其他 0.55em
    return sum(size if ord(ch) > 0x2E80 else size * 0.55 for ch in s)


def wrap_line(s: str, size: int, max_w: float) -> list[str]:
    """太長的自動斷行（md 裡用 <br/> 手動斷的會先拆好，不會走到這裡）。"""
    if text_width(s, size) <= max_w:
        return [s]
    out, cur = [], ""
    for ch in s:
        if cur and text_width(cur + ch, size) > max_w:
            out.append(cur)
            cur = ch
        else:
            cur += ch
    if cur:
        out.append(cur)
    return out


# ---------------------------------------------------------------- 解析 mermaid flowchart 子集
_ID = r"[A-Za-z0-9_\u4e00-\u9fff]+"
_ATOM_RE = re.compile(
    r"\s*(?P<id>" + _ID + r")\s*"
    r"(?:\(\((?P<circle>.*?)\)\)"
    r"|\((?P<round>.*?)\)"
    r"|\{\{(?P<hex>.*?)\}\}"
    r"|\{(?P<diamond>.*?)\}"
    r"|\[\[(?P<sub>.*?)\]\]"
    r"|\[(?P<rect>.*?)\])?",
    re.S,
)
_SIMPLE_ARROW_RE = re.compile(r"\s*(-->|---|-\.->|-\.-|==>|==)\s*")
_LABEL_ARROW_RE = re.compile(
    r"\s*(?:--|==|-\.-)\s*"
    r'(?:"(?P<quoted>[^"]*)"|(?P<plain>[^\->=][^\->=]*?))'
    r"\s*(-->|---|\.->|-\.-|==>|==)\s*"
)
_SUBGRAPH_RE = re.compile(r"^subgraph\s+(" + _ID + r")\b\s*(?:\[(.*)\])?\s*$")
_DIRECTIVE_RE = re.compile(
    r"^(flowchart|graph|direction|classDef|class|style|linkStyle|click|accTitle|accDescr)\b"
)


@dataclass
class Node:
    id: str
    shape: str                    # action / decision / start / end / merge
    lines: list[str]
    lane: str | None
    order: int
    row: int = 0
    w: float = 0.0
    h: float = 0.0
    x: float = 0.0                # 左上角（絕對座標）
    y: float = 0.0
    slot: int | None = None       # 泳道內第幾個欄（None = 整個泳道置中）
    slots: int = 1                # 該列在泳道內切成幾個欄

    @property
    def cx(self) -> float:
        return self.x + self.w / 2

    @property
    def cy(self) -> float:
        return self.y + self.h / 2


@dataclass
class Edge:
    src: str
    dst: str
    label: str = ""
    arrow: bool = True
    dashed: bool = False


@dataclass
class Lane:
    id: str
    title: str
    node_ids: list[str] = field(default_factory=list)
    x: float = 0.0
    w: float = 0.0


def _clean_label(raw: str | None) -> str:
    s = (raw or "").strip()
    if len(s) >= 2 and s[0] == s[-1] and s[0] in "\"'":
        s = s[1:-1]
    return s.strip()


def _split_lines(label: str) -> list[str]:
    parts = re.split(r"<br\s*/?>", label, flags=re.I)
    return [p.strip() for p in parts if p.strip()]


def _shape_from_atom(am: re.Match) -> tuple[str, str | None]:
    """(shape, label)；label 為 None 表示這行沒寫形狀（只有 id）。"""
    circle = am.group("circle")
    if circle is not None:
        label = _clean_label(circle)
        if label == "●":
            return "start", None
        if label == "◉":
            return "end", None
        if label == "◇":
            return "merge", None
        return "start", label
    diamond = am.group("diamond")
    if diamond is not None:
        return "decision", _clean_label(diamond)
    for key in ("round", "rect", "hex", "sub"):
        if am.group(key) is not None:
            return "action", _clean_label(am.group(key))
    return "action", None


def parse(code: str):
    """解析 mermaid flowchart 子集 → (title, lanes, nodes, edges)。"""
    title = ""
    m = re.search(r"^[ \t]*%%[ \t]*swimlane\b(.*)$", code, re.M)
    if m:
        t = re.search(r"title\s*[:=]\s*(.+)$", m.group(1))
        if t:
            title = t.group(1).strip()

    lines = [ln.strip() for ln in code.splitlines()]
    lane_ids = {mm.group(1) for mm in (_SUBGRAPH_RE.match(ln) for ln in lines) if mm}

    lanes: dict[str, Lane] = {}
    nodes: dict[str, Node] = {}
    edges: list[Edge] = []
    cur: Lane | None = None
    order = 0

    for line in lines:
        if not line or line.startswith("%%") or line == "---":
            continue
        if _DIRECTIVE_RE.match(line):
            continue
        m = _SUBGRAPH_RE.match(line)
        if m:
            lid = m.group(1)
            cur = lanes.setdefault(lid, Lane(lid, _clean_label(m.group(2)) or lid))
            continue
        if line == "end":
            cur = None
            continue

        # 一行可能有多個節點與邊: A --> B --> C、D -- "現金付款" --> C1
        seq: list[str] = []
        arrows: list[tuple[str, bool, bool]] = []   # (label, 是否畫箭頭, 是否虛線)
        pos = 0
        while pos < len(line):
            am = _ATOM_RE.match(line, pos)
            if not am:
                break
            nid = am.group("id")
            pos = am.end()
            shape, label = _shape_from_atom(am)
            is_lane_ref = nid in lane_ids and nid not in nodes and label is None
            if not is_lane_ref:
                n = nodes.get(nid)
                if n is None:
                    text = label if label is not None else nid
                    n = Node(nid, shape, _split_lines(text) or [nid],
                             cur.id if cur else None, order)
                    order += 1
                    nodes[nid] = n
                elif label is not None:
                    n.shape = shape
                    n.lines = _split_lines(label) or [nid]
                if n.lane is None and cur is not None:
                    n.lane = cur.id
                if cur is not None and n.lane == cur.id and nid not in cur.node_ids:
                    cur.node_ids.append(nid)
            seq.append(nid)
            if pos >= len(line):
                break
            sm = _SIMPLE_ARROW_RE.match(line, pos)
            if sm:
                op = sm.group(1)
                arrows.append(("", op in ("-->", "==>", "-.->"), op.startswith("-.")))
                pos = sm.end()
                continue
            lm = _LABEL_ARROW_RE.match(line, pos)
            if lm:
                op = lm.group(3)
                lbl = _clean_label(lm.group("quoted") or lm.group("plain") or "")
                arrows.append((lbl, op in ("-->", "==>"), lm.group(0).lstrip().startswith("-.")))
                pos = lm.end()
                continue
            break
        for i, (label, arrow, dashed) in enumerate(arrows):
            edges.append(Edge(seq[i], seq[i + 1], label, arrow, dashed))

    # 泳道對泳道的邊 → 來源泳道最後一個節點 → 目標泳道第一個節點
    resolved: list[Edge] = []
    for e in edges:
        src, dst = e.src, e.dst
        if src in lanes and src not in nodes:
            if not lanes[src].node_ids:
                continue
            src = lanes[src].node_ids[-1]
        if dst in lanes and dst not in nodes:
            if not lanes[dst].node_ids:
                continue
            dst = lanes[dst].node_ids[0]
        if src in nodes and dst in nodes and src != dst:
            resolved.append(Edge(src, dst, e.label, e.arrow, e.dashed))

    return title, lanes, nodes, resolved


# ---------------------------------------------------------------- 排版
def _size_node(n: Node) -> None:
    """依形狀與文字算節點尺寸。"""
    if n.shape == "start":
        n.w = n.h = START_D
    elif n.shape == "end":
        n.w = n.h = END_D
    elif n.shape == "merge":
        n.w, n.h = MERGE_W, MERGE_H
    elif n.shape == "decision":
        tw = max(text_width(t) for t in n.lines)
        n.w = max(340.0, tw * 1.75 + 120)
        n.h = len(n.lines) * LINE_H + 150
    else:  # action：圓角矩形
        wrapped: list[str] = []
        for t in n.lines:
            wrapped.extend(wrap_line(t, FONT_SIZE, MAX_TEXT_W))
        n.lines = wrapped or [n.id]
        tw = max(text_width(t) for t in n.lines)
        n.w = max(MIN_NODE_W, tw + 2 * PAD_X)
        n.h = len(n.lines) * LINE_H + 2 * PAD_Y


def layout(title: str, lanes: dict[str, Lane], nodes: dict[str, Node],
           edges: list[Edge]) -> dict:
    """算所有座標；回傳畫布與外框幾何。"""
    # 1) 分層（最長路徑，忽略回邊）
    pred: dict[str, list[str]] = {nid: [] for nid in nodes}
    for e in edges:
        pred[e.dst].append(e.src)

    rank: dict[str, int] = {}

    def dfs(u: str, stack: tuple = ()) -> int:
        if u in rank:
            return rank[u]
        if u in stack:
            return 0                       # 回邊 → 不計
        r = 0
        for p in pred[u]:
            r = max(r, dfs(p, stack + (u,)) + 1)
        rank[u] = r
        return r

    sys.setrecursionlimit(max(1000, len(nodes) * 10 + 100))
    for nid in nodes:
        dfs(nid)
    rows_sorted = sorted(set(rank.values()))
    row_map = {r: i for i, r in enumerate(rows_sorted)}
    for nid, n in nodes.items():
        n.row = row_map[rank[nid]]

    # 2) 節點尺寸
    for n in nodes.values():
        _size_node(n)

    # 3) 每一列、每條泳道有哪些節點（照宣告順序排）
    groups: dict[tuple[int, str | None], list[Node]] = {}
    for n in sorted(nodes.values(), key=lambda x: x.order):
        groups.setdefault((n.row, n.lane), []).append(n)

    # 3b) 欄位：同一列有多個節點 → 切成等寬的欄（從左到右照宣告順序）；
    #     單一節點若在泳道內的前驅都在同一欄，就繼承那一欄（分岔後留在自己的欄），
    #     否則（合併點/一般節點）整個泳道置中。
    preds_in_lane: dict[str, list[str]] = {nid: [] for nid in nodes}
    for e in edges:
        s, t = nodes[e.src], nodes[e.dst]
        if s.lane == t.lane:
            preds_in_lane[t.id].append(s.id)

    lane_list = list(lanes.values())
    by_lane: dict[str, list[tuple[int, list[Node]]]] = {}
    for (row, lid), group in groups.items():
        if lid is not None:
            by_lane.setdefault(lid, []).append((row, group))
    for lid, rows in by_lane.items():
        for row, group in sorted(rows, key=lambda rg: rg[0]):
            if len(group) > 1:
                for i, n in enumerate(group):
                    n.slot, n.slots = i, len(group)
                continue
            n = group[0]
            pslots = {
                (p.slot, p.slots)
                for p in (nodes[pid] for pid in preds_in_lane[n.id])
                if p.row < n.row and p.slot is not None
            }
            if len(pslots) == 1:
                n.slot, n.slots = next(iter(pslots))

    # 4) 泳道寬度
    need = {l.id: 0.0 for l in lane_list}
    for (row, lid), group in groups.items():
        if lid is None:
            continue
        total = sum(n.w for n in group) + BRANCH_GAP * (len(group) - 1)
        need[lid] = max(need.get(lid, 0.0), total)
    for n in nodes.values():
        if n.slot is not None and n.lane in need:
            need[n.lane] = max(need[n.lane], n.slots * (n.w + BRANCH_GAP))
    for i, l in enumerate(lane_list):
        w = max(MIN_LANE_W, need.get(l.id, 0.0) + 2 * LANE_PAD)
        if len(lane_list) == len(DEFAULT_LANE_WIDTHS):
            w = max(w, float(DEFAULT_LANE_WIDTHS[i]))
        l.w = w

    x = MARGIN
    for l in lane_list:
        l.x = x
        x += l.w
    frame_w = x - MARGIN
    frame_left = MARGIN
    frame_top = TITLE_BAND if title else MARGIN
    header_bottom = frame_top + HEADER_H

    # 5) 列的垂直位置（每列以該列最高的節點為準，垂直置中）
    n_rows = len(rows_sorted)
    row_h = [0.0] * n_rows
    for (row, _lid), group in groups.items():
        row_h[row] = max(row_h[row], max(n.h for n in group))
    row_center: list[float] = []
    y = header_bottom + TOP_PAD
    for r in range(n_rows):
        row_center.append(y + row_h[r] / 2)
        y += row_h[r] + ROW_GAP
    frame_bottom = y - ROW_GAP + BOTTOM_PAD

    # 6) 節點座標
    lane_by_id = {l.id: l for l in lane_list}
    for (row, lid), group in groups.items():
        lane = lane_by_id.get(lid) if lid is not None else None
        for n in group:
            if lane is not None and n.slot is not None:
                cx = lane.x + (n.slot + 0.5) * lane.w / n.slots
            elif lane is not None:
                cx = lane.x + lane.w / 2
            else:
                cx = frame_left + frame_w / 2
            n.x = cx - n.w / 2
            n.y = row_center[row] - n.h / 2

    return {
        "title": title,
        "lanes": lane_list,
        "nodes": nodes,
        "edges": edges,
        "frame": (frame_left, frame_top, frame_w, frame_bottom - frame_top),
        "header_bottom": header_bottom,
        "width": frame_w + 2 * MARGIN,
        "height": frame_bottom + MARGIN,
    }

# ---------------------------------------------------------------- 邊的走線

def _route(edge: Edge, nodes: dict[str, Node]):
    """回傳 (points, 箭頭方向, 標籤位置)；標籤位置為 None 表示沒有標籤。"""
    s, t = nodes[edge.src], nodes[edge.dst]
    scx, scy, tcx, tcy = s.cx, s.cy, t.cx, t.cy

    if s.row == t.row and s.lane != t.lane:
        # 同列跨泳道 → 水平箭頭
        if scx < tcx:
            pts = [(s.x + s.w, scy), (t.x, tcy)]
            head = "right"
            label_at = ((s.x + s.w + t.x) / 2, scy - 16)
        else:
            pts = [(s.x, scy), (t.x + t.w, tcy)]
            head = "left"
            label_at = ((s.x + t.x + t.w) / 2, scy - 16)
    elif abs(scx - tcx) < 0.5 and t.row != s.row:
        # 同一條垂直線 → 直接上下
        if tcy > scy:
            pts = [(scx, s.y + s.h), (tcx, t.y)]
            head = "down"
            label_at = (scx + 16, (s.y + s.h + t.y) / 2 - 6)
        else:
            pts = [(scx, s.y), (tcx, t.y + t.h)]
            head = "up"
            label_at = (scx + 16, (s.y + t.y + t.h) / 2 - 6)
    elif t.shape == "merge" and tcy > scy:
        # 進入合併菱形：垂直落到菱形中心高度，再水平從左右頂點進入
        if scx < tcx:
            tip, head = (t.x, t.cy), "right"
        else:
            tip, head = (t.x + t.w, t.cy), "left"
        pts = [(scx, s.y + s.h), (scx, t.cy), tip]
        label_at = ((scx + tip[0]) / 2, t.cy - 14)
    else:
        # 直角折線（先垂直、再水平、再垂直）
        if tcy > scy:
            mid_y = (s.y + s.h + t.y) / 2
            pts = [(scx, s.y + s.h), (scx, mid_y), (tcx, mid_y), (tcx, t.y)]
            head = "down"
        else:
            mid_y = (s.y + t.y + t.h) / 2
            pts = [(scx, s.y), (scx, mid_y), (tcx, mid_y), (tcx, t.y + t.h)]
            head = "up"
        # 標籤放在靠近目標那一側（兩條分岔標籤才不會疊在一起）
        label_at = (scx + (tcx - scx) * 0.62, mid_y - 14)

    if not edge.label:
        label_at = None
    elif edge.label and s.row == t.row:
        label_at = ((scx + tcx) / 2, scy - 16)
    return pts, head, label_at


def _arrow_head(tip: tuple[float, float], direction: str) -> str:
    x, y = tip
    if direction == "down":
        pts = [(x, y), (x - ARROW_HALF, y - ARROW_LEN), (x + ARROW_HALF, y - ARROW_LEN)]
    elif direction == "up":
        pts = [(x, y), (x - ARROW_HALF, y + ARROW_LEN), (x + ARROW_HALF, y + ARROW_LEN)]
    elif direction == "right":
        pts = [(x, y), (x - ARROW_LEN, y - ARROW_HALF), (x - ARROW_LEN, y + ARROW_HALF)]
    else:
        pts = [(x, y), (x + ARROW_LEN, y - ARROW_HALF), (x + ARROW_LEN, y + ARROW_HALF)]
    return " ".join(f"{px:.1f},{py:.1f}" for px, py in pts)


# ---------------------------------------------------------------- SVG 輸出

def _text(x: float, y: float, s: str, size: int = FONT_SIZE, anchor: str = "middle") -> str:
    return (
        f'<text x="{x:.1f}" y="{y:.1f}" text-anchor="{anchor}" '
        f'font-family={FONT_FAMILY!r} font-size="{size}" fill="{TEXT_COLOR}">{html.escape(s)}</text>'
    )


def _node_svg(n: Node) -> str:
    parts: list[str] = []
    if n.shape == "start":
        r = n.w / 2
        parts.append(
            f'<circle cx="{n.cx:.1f}" cy="{n.cy:.1f}" r="{r:.1f}" fill="{NODE_FILL}" '
            f'stroke="{NODE_STROKE}" stroke-width="{NODE_STROKE_W}"/>'
        )
        parts.append(f'<circle cx="{n.cx:.1f}" cy="{n.cy:.1f}" r="{r * 0.42:.1f}" fill="{LINE_COLOR}"/>')
    elif n.shape == "end":
        r = n.w / 2
        parts.append(
            f'<circle cx="{n.cx:.1f}" cy="{n.cy:.1f}" r="{r:.1f}" fill="{NODE_FILL}" '
            f'stroke="{NODE_STROKE}" stroke-width="{NODE_STROKE_W}"/>'
        )
        parts.append(f'<circle cx="{n.cx:.1f}" cy="{n.cy:.1f}" r="{r * 0.42:.1f}" fill="{LINE_COLOR}"/>')
    elif n.shape == "merge":
        pts = [(n.cx, n.y), (n.x + n.w, n.cy), (n.cx, n.y + n.h), (n.x, n.cy)]
        p = " ".join(f"{px:.1f},{py:.1f}" for px, py in pts)
        parts.append(
            f'<polygon points="{p}" fill="{NODE_FILL}" stroke="{NODE_STROKE}" '
            f'stroke-width="{NODE_STROKE_W}" stroke-linejoin="round"/>'
        )
    elif n.shape == "decision":
        pts = [(n.cx, n.y), (n.x + n.w, n.cy), (n.cx, n.y + n.h), (n.x, n.cy)]
        p = " ".join(f"{px:.1f},{py:.1f}" for px, py in pts)
        parts.append(
            f'<polygon points="{p}" fill="{NODE_FILL}" stroke="{NODE_STROKE}" '
            f'stroke-width="{NODE_STROKE_W}" stroke-linejoin="round"/>'
        )
        parts.extend(_node_text(n))
    else:
        parts.append(
            f'<rect x="{n.x:.1f}" y="{n.y:.1f}" width="{n.w:.1f}" height="{n.h:.1f}" '
            f'rx="{NODE_RX}" ry="{NODE_RX}" fill="{NODE_FILL}" stroke="{NODE_STROKE}" '
            f'stroke-width="{NODE_STROKE_W}"/>'
        )
        parts.extend(_node_text(n))
    return "\n    ".join(parts)


def _node_text(n: Node) -> list[str]:
    out: list[str] = []
    k = len(n.lines)
    for i, line in enumerate(n.lines):
        cy = n.cy + (i - (k - 1) / 2) * LINE_H
        out.append(_text(n.cx, cy + FONT_SIZE * 0.36, line))
    return out

def to_svg(g: dict) -> str:
    """組出整張圖的 SVG 字串（白色背景 → 標題 → 泳道外框 → 標題列 → 邊 → 節點 → 邊標籤）。"""
    fx, fy, fw, fh = g["frame"]
    lanes: list[Lane] = g["lanes"]
    nodes: dict[str, Node] = g["nodes"]
    edges: list[Edge] = g["edges"]
    W, H = g["width"], g["height"]
    header_bottom = g["header_bottom"]
    out: list[str] = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{W:.0f}" height="{H:.0f}" '
        f'viewBox="0 0 {W:.0f} {H:.0f}">',
        f'  <rect x="0" y="0" width="{W:.0f}" height="{H:.0f}" fill="#ffffff"/>',
    ]

    # 圖標題
    if g["title"]:
        out.append(
            "  " + _text(fx + fw / 2, fy - 58, g["title"], TITLE_FONT)
        )

    # 泳道外框（mermaid cluster 配色）
    out.append(
        f'  <rect x="{fx:.1f}" y="{fy:.1f}" width="{fw:.1f}" height="{fh:.1f}" '
        f'fill="{LANE_FILL}" stroke="{LANE_STROKE}" stroke-width="{FRAME_STROKE}"/>'
    )
    # 標題列分隔線
    out.append(
        f'  <line x1="{fx:.1f}" y1="{header_bottom:.1f}" x2="{fx + fw:.1f}" '
        f'y2="{header_bottom:.1f}" stroke="{LANE_STROKE}" stroke-width="{FRAME_STROKE}"/>'
    )
    # 泳道分隔線與泳道標題
    for l in lanes[1:]:
        out.append(
            f'  <line x1="{l.x:.1f}" y1="{fy:.1f}" x2="{l.x:.1f}" y2="{fy + fh:.1f}" '
            f'stroke="{LANE_STROKE}" stroke-width="{FRAME_STROKE}"/>'
        )
    for l in lanes:
        out.append("  " + _text(l.x + l.w / 2, fy + HEADER_H / 2 + FONT_SIZE * 0.36, l.title))

    # 邊（先畫線與箭頭，節點蓋在上面）
    labels: list[str] = []
    for e in edges:
        pts, head, label_at = _route(e, nodes)
        d = " ".join(f"{x:.1f},{y:.1f}" for x, y in pts)
        dash = ' stroke-dasharray="14 10"' if e.dashed else ""
        out.append(
            f'  <polyline points="{d}" fill="none" stroke="{LINE_COLOR}" '
            f'stroke-width="{EDGE_STROKE_W}" stroke-linejoin="miter"{dash}/>'
        )
        if e.arrow:
            out.append(
                f'  <polygon points="{_arrow_head(pts[-1], head)}" fill="{LINE_COLOR}"/>'
            )
        if label_at is not None:
            labels.append("  " + _text(label_at[0], label_at[1], e.label))

    # 節點
    for n in nodes.values():
        out.append("  " + _node_svg(n))

    # 邊標籤（蓋在最上層）
    out.extend(labels)
    out.append("</svg>")
    return "\n".join(out)


# ---------------------------------------------------------------- 轉成 PNG（headless Chromium）

def _chrome() -> tuple[str, list[str]]:
    """(執行檔路徑, 附加參數)：先看 tools/puppeteer-config.json，再試常見路徑。"""
    args: list[str] = []
    try:
        cfg = json.loads(PUPPETEER_CONFIG.read_text(encoding="utf-8"))
        if isinstance(cfg.get("args"), list):
            args = [str(a) for a in cfg["args"]]
        p = cfg.get("executablePath")
        if p and Path(p).is_file():
            return p, args
    except (OSError, ValueError):
        pass
    for cand in ("chromium", "chromium-browser", "google-chrome", "google-chrome-stable"):
        found = shutil.which(cand)
        if found:
            return found, args
    raise RuntimeError("找不到可用的 Chrome/Chromium（請檢查 tools/puppeteer-config.json）")


def _svg_to_png(svg: str, out_png: Path, width: float, height: float, scale: float = 2) -> None:
    """用 headless Chromium 把 SVG 畫成 PNG（scale 倍解析度）。"""
    page_html = (
        "<!doctype html><meta charset='utf-8'>"
        "<style>html,body{margin:0;padding:0;background:#ffffff}</style>" + svg
    )
    with tempfile.TemporaryDirectory() as td:
        page = Path(td) / "page.html"
        page.write_text(page_html, encoding="utf-8")
        shot = Path(td) / "out.png"
        chrome, extra_args = _chrome()
        cmd = [
            chrome,
            "--headless",
            "--disable-gpu",
            "--hide-scrollbars",
            "--default-background-color=FFFFFFFF",
            f"--force-device-scale-factor={scale}",
            f"--window-size={int(round(width))},{int(round(height))}",
            f"--screenshot={shot}",
            *extra_args,           # tools/puppeteer-config.json 的 args（--no-sandbox 等）
            page.as_uri(),
        ]
        r = subprocess.run(cmd, capture_output=True, text=True)
        if not shot.is_file() or shot.stat().st_size == 0:
            raise RuntimeError("Chromium 截圖失敗:\n" + (r.stdout or "") + (r.stderr or ""))
        out_png.parent.mkdir(parents=True, exist_ok=True)
        shutil.move(str(shot), str(out_png))


def render_to_png(code: str, out_png: Path, scale: float = 2) -> Path:
    """mermaid flowchart（含 %% swimlane）→ PNG。"""
    title, lanes, nodes, edges = parse(code)
    g = layout(title, lanes, nodes, edges)
    svg = to_svg(g)
    _svg_to_png(svg, out_png, g["width"], g["height"], scale=scale)
    return out_png


def main() -> None:
    import argparse

    ap = argparse.ArgumentParser(description="mermaid flowchart → 雙泳道活動圖 PNG")
    ap.add_argument("src", help="輸入的 .mmd 檔")
    ap.add_argument("dst", help="輸出的 .png 檔（或 .svg）")
    ap.add_argument("--scale", type=float, default=2.0, help="PNG 解析度倍數（預設 2）")
    args = ap.parse_args()

    code = Path(args.src).read_text(encoding="utf-8")
    dst = Path(args.dst)
    if dst.suffix.lower() == ".svg":
        title, lanes, nodes, edges = parse(code)
        g = layout(title, lanes, nodes, edges)
        dst.write_text(to_svg(g), encoding="utf-8")
    else:
        render_to_png(code, dst, scale=args.scale)
    print(f"輸出 {dst}")


if __name__ == "__main__":
    main()
