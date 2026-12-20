#!/usr/bin/env python3
"""LaTeX 數學式 -> MathML（給 ODT 內嵌公式物件用）。

只做常見的數學排版語法，目標是讓報告裡的
`$$...$$`、`$...$`、`\\(...\\)` 在 LibreOffice（ODT/PDF）能正常顯示。
不支援完整 LaTeX（巨集、套件、複雜環境）；遇到不認得的指令會當成普通文字輸出。
"""
from __future__ import annotations

import re

GREEK = {
    "alpha": "α", "beta": "β", "gamma": "γ", "delta": "δ", "epsilon": "ϵ",
    "varepsilon": "ε", "zeta": "ζ", "eta": "η", "theta": "θ", "vartheta": "ϑ",
    "iota": "ι", "kappa": "κ", "lambda": "λ", "mu": "μ", "nu": "ν",
    "xi": "ξ", "omicron": "ο", "pi": "π", "varpi": "ϖ", "rho": "ρ",
    "varrho": "ϱ", "sigma": "σ", "varsigma": "ς", "tau": "τ", "upsilon": "υ",
    "phi": "ϕ", "varphi": "φ", "chi": "χ", "psi": "ψ", "omega": "ω",
    "Gamma": "Γ", "Delta": "Δ", "Theta": "Θ", "Lambda": "Λ", "Xi": "Ξ",
    "Pi": "Π", "Sigma": "Σ", "Upsilon": "Υ", "Phi": "Φ", "Psi": "Ψ",
    "Omega": "Ω",
}

SYMBOLS = {
    "times": "×", "cdot": "⋅", "div": "÷", "pm": "±", "mp": "∓",
    "approx": "≈", "sim": "∼", "simeq": "≃", "cong": "≅", "equiv": "≡",
    "leq": "≤", "le": "≤", "geq": "≥", "ge": "≥", "neq": "≠", "ne": "≠",
    "lt": "<", "gt": ">", "propto": "∝", "infty": "∞", "partial": "∂",
    "nabla": "∇", "forall": "∀", "exists": "∃", "in": "∈", "notin": "∉",
    "subset": "⊂", "supset": "⊃", "subseteq": "⊆", "supseteq": "⊇",
    "cup": "∪", "cap": "∩", "emptyset": "∅", "varnothing": "∅",
    "to": "→", "rightarrow": "→", "leftarrow": "←", "leftrightarrow": "↔",
    "Rightarrow": "⇒", "Leftarrow": "⇐", "Leftrightarrow": "⇔",
    "mapsto": "↦", "ldots": "…", "cdots": "⋯", "dots": "…", "vdots": "⋮",
    "ddots": "⋱", "circ": "∘", "degree": "°", "prime": "′", "angle": "∠",
    "perp": "⊥", "parallel": "∥", "therefore": "∴", "because": "∵",
    "sum": "∑", "prod": "∏", "int": "∫", "oint": "∮",
    "lvert": "|", "rvert": "|", "vert": "|", "Vert": "‖", "mid": "|",
    "langle": "⟨", "rangle": "⟩", "lfloor": "⌊", "rfloor": "⌋",
    "lceil": "⌈", "rceil": "⌉",
    "%": "%", "&": "&", "#": "#", "_": "_", "$": "$",
    "{": "{", "}": "}", "|": "‖",
}

SPACES = {
    ",": "0.1667em", ":": "0.2222em", ";": "0.2778em", ">": "0.2222em",
    "!": "-0.1667em", " ": "0.25em", "quad": "1em", "qquad": "2em",
    "enspace": "0.5em", "thinspace": "0.1667em",
}

FUNCTIONS = {
    "sin", "cos", "tan", "cot", "sec", "csc", "arcsin", "arccos", "arctan",
    "sinh", "cosh", "tanh", "log", "ln", "lg", "exp", "lim", "max", "min",
    "sup", "inf", "det", "dim", "ker", "deg", "gcd", "arg",
}

ENV_DELIMS = {
    "pmatrix": ("(", ")"),
    "bmatrix": ("[", "]"),
    "Bmatrix": ("{", "}"),
    "vmatrix": ("|", "|"),
    "Vmatrix": ("‖", "‖"),
    "cases": ("{", ""),
}


def esc(s: str) -> str:
    return (
        s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    )


def is_cjk(ch: str) -> bool:
    o = ord(ch)
    return (
        0x2E80 <= o <= 0x9FFF
        or 0x3000 <= o <= 0x303F
        or 0xF900 <= o <= 0xFAFF
        or 0xFF00 <= o <= 0xFFEF
    )


def _split_top(s: str, sep: str) -> list[str]:
    """依 sep 切開，忽略 {} 與 \\begin..\\end 內的 sep。"""
    out, buf, depth, i = [], [], 0, 0
    while i < len(s):
        if s.startswith("\\begin", i):
            depth += 1
            buf.append("\\begin")
            i += 6
            continue
        if s.startswith("\\end", i):
            depth -= 1
            buf.append("\\end")
            i += 4
            continue
        if s[i] == "{":
            depth += 1
        elif s[i] == "}":
            depth -= 1
        if depth == 0 and s.startswith(sep, i):
            out.append("".join(buf))
            buf = []
            i += len(sep)
            continue
        buf.append(s[i])
        i += 1
    out.append("".join(buf))
    return out


class LatexParser:
    def __init__(self, src: str):
        self.s = src
        self.i = 0

    def peek(self) -> str:
        return self.s[self.i] if self.i < len(self.s) else ""

    def skip_ws(self):
        while self.i < len(self.s) and self.s[self.i] in " \t\r\n":
            self.i += 1

    def read_raw_group(self) -> str:
        """讀 `{...}` 內原文（支援巢狀大括號），回傳內容字串。"""
        self.skip_ws()
        if self.peek() != "{":
            if not self.peek():
                return ""
            ch = self.s[self.i]
            self.i += 1
            return ch
        self.i += 1
        start = self.i
        depth = 1
        while self.i < len(self.s):
            c = self.s[self.i]
            if c == "{":
                depth += 1
            elif c == "}":
                depth -= 1
                if depth == 0:
                    raw = self.s[start:self.i]
                    self.i += 1
                    return raw
            self.i += 1
        return self.s[start:]

    def read_command(self) -> str:
        """目前位置在 `\\`，讀出指令名稱（或單一字元）。"""
        self.i += 1
        if not self.peek():
            return ""
        if not self.peek().isalpha():
            c = self.s[self.i]
            self.i += 1
            return c
        start = self.i
        while self.i < len(self.s) and self.s[self.i].isalpha():
            self.i += 1
        if self.peek() == "*":  # \operatorname* 等
            self.i += 1
        return self.s[start:self.i]

    def parse_arg(self) -> str:
        """解析一個參數（群組或單一 token），回傳 MathML 片段。"""
        self.skip_ws()
        if self.peek() == "{":
            self.i += 1
            parts = self.parse_sequence("}")
            if self.peek() == "}":
                self.i += 1
            if len(parts) == 1:
                return parts[0]
            return "<mrow>" + "".join(parts) + "</mrow>"
        if self.peek() == "\\":
            cmd = self.read_command()
            return self.render_command(cmd)
        if not self.peek():
            return ""
        ch = self.s[self.i]
        self.i += 1
        return self.render_char(ch)

    def render_char(self, ch: str) -> str:
        if is_cjk(ch):
            # 收集連續 CJK 字元
            buf = [ch]
            while self.peek() and is_cjk(self.peek()):
                buf.append(self.s[self.i])
                self.i += 1
            return f"<mtext>{esc(''.join(buf))}</mtext>"
        if ch.isdigit() or (ch == "." and self.peek().isdigit()):
            start = self.i - 1
            while self.i < len(self.s) and (self.s[self.i].isdigit() or self.s[self.i] == "."):
                self.i += 1
            return f"<mn>{esc(self.s[start:self.i])}</mn>"
        if ch.isalpha() and ord(ch) < 128:
            return f"<mi>{esc(ch)}</mi>"
        if ch == "-":
            return "<mo>−</mo>"
        if ch == "*":
            return "<mo>∗</mo>"
        if ch == "'":
            return "<mo>′</mo>"
        if ch in "+=":
            return f"<mo>{esc(ch)}</mo>"
        if ch in "<>":
            return f"<mo>{'&lt;' if ch == '<' else '&gt;'}</mo>"
        if ch in ",;:.!?/()[]|@~":
            if ch == "~":
                return '<mspace width="0.25em"/>'
            return f"<mo>{esc(ch)}</mo>"
        if ch == "\\":
            return ""
        return f"<mo>{esc(ch)}</mo>"

    def read_env(self) -> str:
        name = self.read_raw_group()
        body_start = self.i
        # 找對應的 \end{name}
        pat = re.compile(r"\\end\s*\{" + re.escape(name) + r"\}")
        m = pat.search(self.s, self.i)
        if not m:
            body = self.s[body_start:]
            self.i = len(self.s)
        else:
            body = self.s[body_start:m.start()]
            self.i = m.end()
        rows = _split_top(body, "\\\\")
        row_xml = []
        max_cols = 1
        cells_rows = []
        for row in rows:
            if not row.strip():
                continue
            cells = _split_top(row, "&")
            max_cols = max(max_cols, len(cells))
            cells_rows.append(cells)
        for cells in cells_rows:
            tds = []
            for cell in cells:
                inner = "".join(LatexParser(cell.strip()).parse_sequence(None))
                tds.append(f"<mtd>{inner}</mtd>")
            row_xml.append("<mtr>" + "".join(tds) + "</mtr>")
        table = "<mtable>" + "".join(row_xml) + "</mtable>"
        left, right = ENV_DELIMS.get(name, ("", ""))
        if name == "matrix":
            return table
        pre = f"<mo>{esc(left)}</mo>" if left else ""
        post = f"<mo>{esc(right)}</mo>" if right else ""
        return f"<mrow>{pre}{table}{post}</mrow>"

    def render_command(self, cmd: str) -> str:
        if cmd in GREEK:
            return f"<mi>{GREEK[cmd]}</mi>"
        if cmd in SYMBOLS:
            return f"<mo>{esc(SYMBOLS[cmd])}</mo>"
        if cmd in SPACES:
            return f'<mspace width="{SPACES[cmd]}"/>'
        if cmd in FUNCTIONS:
            return f'<mi mathvariant="normal">{cmd}</mi>'
        if cmd in ("displaystyle", "textstyle", "scriptstyle", "scriptscriptstyle", "limits", "nolimits"):
            return ""
        if cmd in ("text", "textrm", "mbox", "textnormal", "hbox"):
            raw = self.read_raw_group()
            return f'<mtext xml:space="preserve">{esc(raw)}</mtext>'
        if cmd in ("textbf", "mathbf", "boldsymbol", "bm"):
            raw = self.read_raw_group()
            return f'<mtext mathvariant="bold">{esc(raw)}</mtext>'
        if cmd in ("textit", "mathit"):
            raw = self.read_raw_group()
            return f'<mtext mathvariant="italic">{esc(raw)}</mtext>'
        if cmd in ("mathrm", "operatorname", "mathsf", "mathtt"):
            raw = self.read_raw_group()
            return f'<mi mathvariant="normal">{esc(raw)}</mi>'
        if cmd in ("frac", "dfrac", "tfrac", "cfrac"):
            num = self.parse_arg()
            den = self.parse_arg()
            return f"<mfrac><mrow>{num}</mrow><mrow>{den}</mrow></mfrac>"
        if cmd == "binom":
            n = self.parse_arg()
            k = self.parse_arg()
            return (
                "<mrow><mo>(</mo><mfrac linethickness=\"0\"><mrow>"
                + n + "</mrow><mrow>" + k + "</mrow></mfrac><mo>)</mo></mrow>"
            )
        if cmd == "sqrt":
            self.skip_ws()
            index = None
            if self.peek() == "[":
                end = self.s.find("]", self.i)
                if end > 0:
                    index = "".join(LatexParser(self.s[self.i + 1:end]).parse_sequence(None))
                    self.i = end + 1
            base = self.parse_arg()
            if index is not None:
                return f"<mroot><mrow>{base}</mrow><mrow>{index}</mrow></mroot>"
            return f"<msqrt>{base}</msqrt>"
        if cmd in ("overline", "bar"):
            arg = self.parse_arg()
            return f"<mover><mrow>{arg}</mrow><mo>‾</mo></mover>"
        if cmd == "underline":
            arg = self.parse_arg()
            return f"<munder><mrow>{arg}</mrow><mo>_</mo></munder>"
        if cmd in ("hat", "widehat"):
            arg = self.parse_arg()
            return f"<mover><mrow>{arg}</mrow><mo>^</mo></mover>"
        if cmd in ("tilde", "widetilde"):
            arg = self.parse_arg()
            return f"<mover><mrow>{arg}</mrow><mo>~</mo></mover>"
        if cmd == "vec":
            arg = self.parse_arg()
            return f"<mover><mrow>{arg}</mrow><mo>→</mo></mover>"
        if cmd in ("dot", "ddot"):
            arg = self.parse_arg()
            dot = "˙" if cmd == "dot" else "¨"
            return f"<mover><mrow>{arg}</mrow><mo>{dot}</mo></mover>"
        if cmd in ("left", "right", "big", "Big", "bigg", "Bigg", "bigl", "bigr", "Bigl", "Bigr"):
            # 下一個 token 是括號／定界符
            self.skip_ws()
            if self.peek() == "\\":
                c2 = self.read_command()
                if c2 in ("{", "}"):
                    return f"<mo>{esc(c2)}</mo>"
                if c2 in SYMBOLS:
                    return f"<mo>{esc(SYMBOLS[c2])}</mo>"
                return f"<mo>{esc(c2)}</mo>"
            if self.peek():
                ch = self.s[self.i]
                self.i += 1
                if ch == ".":
                    return ""
                return f'<mo stretchy="true">{esc(ch)}</mo>'
            return ""
        if cmd == "begin":
            return self.read_env()
        if cmd == "\\":
            return '<mspace linebreak="newline"/>'
        if cmd in ("!",) or not cmd:
            return ""
        # 不認得：原樣當文字
        return f"<mtext>{esc(cmd)}</mtext>"

    def parse_sequence(self, stop: str | None) -> list[str]:
        out: list[str] = []
        while self.i < len(self.s):
            ch = self.peek()
            if stop and ch == stop:
                break
            if ch in " \t\r\n":
                self.i += 1
                continue
            if ch == "\\":
                cmd = self.read_command()
                if cmd == "end":
                    # 沒對應的 \end：吃掉環境名稱
                    self.read_raw_group()
                    break
                out.append(self.render_command(cmd))
                continue
            if ch == "{":
                self.i += 1
                parts = self.parse_sequence("}")
                if self.peek() == "}":
                    self.i += 1
                out.append("<mrow>" + "".join(parts) + "</mrow>")
                continue
            if ch == "}":
                break
            if ch in "^_":
                self.i += 1
                arg = self.parse_arg()
                base = out.pop() if out else ""
                if ch == "^":
                    if mm := re.fullmatch(r"<msub>(.*?)</msub>", base):
                        out.append(f"<msubsup>{mm.group(1)}{arg}</msubsup>")
                    else:
                        out.append(f"<msup>{base}{arg}</msup>")
                else:
                    if mm := re.fullmatch(r"<msup>(.*?)</msup>", base):
                        out.append(f"<msubsup>{mm.group(1)}{mm.group(2)}{arg}</msubsup>")
                    else:
                        out.append(f"<msub>{base}{arg}</msub>")
                continue
            if ch == "&":
                self.i += 1
                continue
            self.i += 1
            out.append(self.render_char(ch))
        return out


def latex_to_mathml(latex: str) -> str:
    """回傳 <math> 元素字串（含 MathML）。"""
    latex = latex.strip()
    p = LatexParser(latex)
    parts = p.parse_sequence(None)
    body = "".join(parts) if parts else "<mrow/>"
    if len(parts) != 1:
        body = f"<mrow>{body}</mrow>"
    return (
        '<math xmlns="http://www.w3.org/1998/Math/MathML" display="block">'
        f"<semantics><mrow>{body}</mrow>"
        f'<annotation encoding="application/x-tex">{esc(latex)}</annotation>'
        "</semantics></math>"
    )


def latex_to_odf_formula(latex: str) -> str:
    """回傳 ODT 內嵌公式物件 content.xml 的內容。"""
    return (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        + latex_to_mathml(latex)
    )
