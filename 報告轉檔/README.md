# Markdown → ODT 轉換工具（專研報告格式）

依 `/home/ggd/Course/專題/new_專研格式規定.pdf`（銘傳大學資工系專研報告格式規範）套用格式。
位置：`/home/ggd/Note/軟體工程/報告轉檔/`

## 檔案

| 檔案 | 說明 |
| --- | --- |
| `apply_format.py` | 將 LibreOffice 匯出的 ODT 套用規範樣式（改 `styles.xml` / `content.xml`） |
| `insert_indexes.py` | 用 UNO 在「目錄／圖目錄／表目錄」標題後插入 Writer 索引並更新頁碼 |
| `render_mermaid.py` | 把 md 裡的 ` ```mermaid ` 區塊渲染成 PNG（有 `%% swimlane` 標記的改走 `render_swimlane.py`） |
| `render_swimlane.py` | mermaid flowchart → **直式雙泳道活動圖** PNG（版型同 E16 原圖、配色沿用 mermaid 預設主題） |
| `latex_mathml.py` | LaTeX 數學式 → MathML（給 ODT 內嵌公式物件用） |
| `apply_format.py` | 另負責把 `$$...$$`／`$...$` 換成 ODT 內嵌公式物件（Object N） |
| `formula-settings.xml` | 內嵌公式物件的 settings 範本（`FontNameText` 改成標楷體，避免中文量寬錯誤、字重疊） |
| `build.sh` | 一鍵：`mermaid → PNG`、`md → odt → 套格式 → 插入目錄索引 → pdf` |
| `tools/` | `@mermaid-js/mermaid-cli`、`mermaid` 13（sequence／usecase 圖用）與設定（`puppeteer-config.json`、`mermaid-config.json`） |
| `tools/render_mermaid13.cjs` | 用 `mermaid` 13 + puppeteer 渲染 sequenceDiagram（支援 `<u>…</u>` 底線）與 usecase（use case 圖，actor 為 UML 小人） |

## 用法

md 放哪裡都可以（產出的 `.odt` / `.pdf` 會跟 md 同目錄），從任何目錄執行都可以：

```sh
# 在報告轉檔資料夾內
cd /home/ggd/Note/軟體工程/報告轉檔
./build.sh ../report.md

# 或在軟體工程資料夾內
cd /home/ggd/Note/軟體工程
./報告轉檔/build.sh report.md
```

產出：`report.odt`（已套用格式、圖片已嵌入）、`report.pdf`（檢查用）；
mermaid 圖會產生 `mermaid_<雜湊>.png`，固定放在 `報告轉檔/mermaid/`（未改內容會重用快取）。

## Mermaid 圖（自動轉 PNG）

md 裡直接寫 fenced code block 即可，`build.sh` 會先渲染成高解析度 PNG 再轉 ODT：

````markdown
```mermaid
flowchart LR
  A[開始] --> B[結束]
```

圖 2-1 流程圖
````

- 由 `render_mermaid.py` 解析 ` ```mermaid ` / `~~~mermaid` 區塊，呼叫 `tools/` 內的
  `@mermaid-js/mermaid-cli`（`mmdc`，v12.2.0）以 `-s 3` 輸出
  `報告轉檔/mermaid/mermaid_<雜湊>.png`（固定資料夾，跟 md 放哪無關），
  並把區塊換成圖片連結（相對 md 的路徑，如 `報告轉檔/mermaid/mermaid_x.png`），
  所以後面的 `圖 X-Y ...` 仍會變圖說。`apply_format.py` 嵌入時會把子目錄路徑
  （`../報告轉檔/mermaid/x.png`）對回實際檔案，並以扁平名稱放進 `Pictures/`。
- 快取 key = 區塊內容 + `tools/mermaid-config.json` + mmdc 版本；設定或 mermaid 版本沒改就沿用既有 PNG，
  改了就只重畫受影響的圖。改 config 字型後第一次 build 會全部重畫，之後又全部命中快取。
  舊版（只算區塊內容）的 `mermaid_<舊雜湊>.png` 若還在，會自動改名沿用、不用重畫。
- 不使用遠端服務、不需要瀏覽器外掛；`tools/puppeteer-config.json` 指向本機已快取的
  Playwright headless Chromium（`~/.cache/ms-playwright/chromium_headless_shell-1255/...`）。
- 字型設定在 `tools/mermaid-config.json`：`標楷體 → Times New Roman → Noto Serif CJK TC`，
  圖內文字在無標楷體的機器會回退。本機的標楷體是 `kaiu.ttf`，fontconfig 註冊名稱是
  `DFKai-SB`（中文名稱 `標楷體` 有在 family 列表中，`fc-match 標楷體` 可命中），
  mermaid 設定用中文名即可。
- 排版：`apply_format.py` 會把 `mermaid_*.png` 依實際像素比例縮放到版面內
  （寬 ≤ 15.92cm、高 ≤ 6.5in），並讓圖片段落與圖說留在同一頁
  （LibreOffice 匯入預設會把圖片最大邊壓到 250pt，圖表會太小）。
- 換機器／重新安裝 mmdc（需要 Node.js + 可用的 Chrome/Chromium）：

  ```sh
  cd tools
  PUPPETEER_SKIP_DOWNLOAD=1 npm install @mermaid-js/mermaid-cli
  # 若 Chrome 路徑不同，改 tools/puppeteer-config.json 的 executablePath
  ```

- 圖產生後一律放在 `報告轉檔/mermaid/mermaid_<雜湊>.png`，未改內容時下次 build 會直接重用。

### Sequence diagram 的 UML 底線（mermaid 13）

- `mmdc` 12.2.0 內建的 mermaid 12 在 `sequenceDiagram` 的 participant／訊息／note 標籤**不支援 HTML 標籤**，寫 `<u>…</u>` 會變成字面文字；所以 `sequenceDiagram` 區塊改由 `render_mermaid.py` 呼叫 `tools/render_mermaid13.cjs`（`tools/node_modules/mermaid` 13.0.0 + puppeteer，`-s 3`、白底）渲染。其他圖種照舊走 `mmdc`。
- 色彩／外觀：mermaid 13 的 `default` 主題換過配色，腳本會把 `mermaid-config.json` 的 `theme: default` 對應到 v13 的 `classic`（即 v12 的 default），sequence 圖和其他 mmdc 圖風格一致；字型、`useMaxWidth` 等設定沿用同一份 `mermaid-config.json`。
- **自動底線**：`participant ID as :訂單畫面` 或 `participant ID as 物件:類別` 這種實例 lifeline，渲染時自動包成 `<u>…</u>`（依 UML 慣例，實例名稱畫底線；`actor 員工` 這種沒有冒號的角色名稱不變）。原 mermaid 原始碼不用改。
- **手動底線**：任何 participant／actor／訊息／note 文字都可以自己寫 `<u>…</u>`（例如 `A->>B: <u>createOrder()</u>`）；已含 `<u>` 的標籤不會重複包。
- 快取 key 多了 `sequence-mermaid13` 與 mermaid 13 版本，所以改版後第一次 build 只會重畫 sequence 圖；舊的（mmdc 12 畫的、沒底線的）sequence PNG 不會被沿用。
- 重新安裝 tools：`cd tools && npm install`（需要 `mermaid@13.0.0`；`package.json` 已列）。舊圖若只想用 mermaid 12 的 sequence 外觀會有些微差異（v13 版面略不同）。

### Use case 圖（`usecase`，mermaid 13）

- mermaid 的 use case 圖用 `usecase` 開頭（mermaid 12 只認 `usecase-beta`），`render_mermaid.py` 會把含 `usecase`／`usecase-beta` 的區塊改走 `tools/render_mermaid13.cjs`（mermaid 13），和 sequence 圖一樣快取 key 帶 `usecase-mermaid13`。
- **actor 預設就是 UML 小人**（stick figure，紫色線條）。`@{ type: hollow }`／`@{ type: awesome }`／`@{ icon: "fa:user" }` 是其他變體。
- 語法重點（`usecase` 不是 flowchart，寫法不同）：

  ````markdown
  ```mermaid
  usecase
    direction LR
    actor Customer("顧客")
    actor Admin("管理員")@{ type: hollow }
    systemBoundary OrderSystem["訂單系統"]
      Checkout("下單")
      Login("登入")
    end
    Customer --> Checkout
    Customer --> Login
    Checkout ..> : include Login
  ```
  ````

  - ID 只能用 `[A-Za-z0-9_]`，中文要放括號標籤：`actor Customer("顧客")`（不能寫 `actor 顧客(...)`）。
  - 每行一句 statement；`systemBoundary 名稱["顯示文字"]` … `end` 包住框內 use case；boundary 本身不能當連線端點（要連到框內某個 use case）。
  - `A --> B` 關聯、`A ..> : include B`／`..> : extend B`、`A --|> B` 一般化（endpoint 必須都是 actor 或都是 use case）。

## LaTeX 數學式（自動轉成 ODT 公式物件）

md 裡可以直接寫 LaTeX，`build.sh`（`apply_format.py`）會轉成 Writer 可編輯的內嵌公式物件：

````markdown
行內公式 $x_i^2 + \frac{a}{b} \leq 1$

$$\text{年度淨效益} = \text{年度效益} - \text{年度營運支出} = 2{,}168{,}000 \text{ 元／年}$$
````

- 區塊公式（整段只有 `$$...$$`）：段落改用 `Equation` 樣式（置中），內容是內嵌 Math 物件
  （`Object N/content.xml` 的 MathML，另附 `settings.xml`）；`insert_indexes.py`／LibreOffice
  會自動量測公式大小，所以 frame 不用寫死寬高。
- 行內公式：段落文字裡的 `$...$`（`\(...\)` 在 LibreOffice 匯入 Markdown 時會被當跳脫字元處理）
  會換成 `text:anchor-type="as-char"` 的公式物件，跟文字同一行。
- 支援的 LaTeX：`\text{…}`（可含中文）、`\times` `\cdot` `\div` `\pm` 等符號、希臘字母、
  上下標與 `\frac` `\sqrt` `\overline`、`\begin{cases}`／`pmatrix`／`matrix` 等常見環境；
  不完整的 LaTeX（自訂巨集、套件）不保證。
- 公式內的 `\text{中文}` 用標楷體（`DFKai-SB`）排版：`formula-settings.xml` 把公式的
  `FontNameText` 設成標楷體，否則 LibreOffice Math 會用 Liberation Serif 的度量排中文，字會重疊。
- 其它檔案：`latex_mathml.py`（LaTeX → MathML）；`formula-settings.xml`（公式 settings 範本）。


## 雙泳道活動圖（`%% swimlane`，`render_swimlane.py`）

mermaid 的 `flowchart` 做不出「直的兩欄泳道 + 泳道標題列」：只要 subgraph 內有節點連到外面，
`direction TB` 就會失效（改連 subgraph 也只有欄位並排，沒有標題列/直角折線）。
所以另外寫了 `render_swimlane.py`：**吃同一份 mermaid flowchart**，自己排版成 UML 雙泳道活動圖，
但配色/字型沿用 mermaid default theme（節點 `#ECECFF`/`#9370DB`、泳道 `#ffffde`/`#aaaa33`、
線與文字 `#333333`、標楷體），跟其他 mermaid 圖放在同一份報告裡風格一致。

````markdown
```mermaid
%% swimlane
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
````

- 區塊第一行寫 `%% swimlane`（圖內不畫標題，圖說和其他圖片一樣用 md 的 `**圖 X-Y　…**` 段落，會進圖目錄）；`render_mermaid.py`
  偵測到就改呼叫 `render_swimlane.render_to_png()`，輸出仍是
  `報告轉檔/mermaid/mermaid_<雜湊>.png`（快取 key 多了 `swimlane` 標記，不會和一般 mermaid 圖撞）。
- `%% swimlane` 是 mermaid 註解，在 Obsidian / 編輯器裡還是一般的 mermaid 圖（只是變橫的）；不加標記就走原路徑（mmdc）。
- 語法對應：
  - `subgraph 名稱["標題"]` → 一條泳道（左右並排、直的欄；外框與分隔線用泳道配色，標題列在框內最上方）。
  - `("…")` / `["…"]` → 圓角矩形動作；`{"…"}` → 決策菱形；`(("●"))` → 起始點；
    `(("◉"))` → 結束點；`(("◇"))` → 合併菱形；`<br/>` → 節點內換行。
  - 邊：`A --> B`（可跨泳道）、`-- "標籤" -->`（分支標籤，建議寫 `-- "[現金付款]" -->`）、
    `-.->` 虛線；也接受 `員工 --> 系統`（＝來源泳道最後一個節點 → 目標泳道第一個節點）。
- 排版規則：全部邊做最長路徑分層（同一層＝同一水平線，每條泳道內置中對齊）；分岔後各自留在自己的欄；
  同欄＝直線、跨欄/跨泳道＝直角折線（由來源底部 → 中線 → 目標頂部）；進合併菱形→
  垂直落到菱形中心高度再水平進左右頂點；同列左右跨泳道＝水平箭頭。
- 兩條泳道時寬度固定照原圖比例（員工 652、系統 1512，外框 58..2222），節點太寬才自動加寬。
- 需要 `PIL`（量文字寬度，找不到會用估的）與本機已有的 headless Chromium
  （讀 `tools/puppeteer-config.json` 的 `executablePath`）把 SVG 截成 PNG（`-s 2`）。
- 單獨測試：`python3 render_swimlane.py diagram.mmd out.png`（或 `out.svg` 看向量圖）。

## 轉檔方式

LibreOffice 26.2 已**原生支援 Markdown 匯入**（不需 pandoc，本機也沒有 pandoc）：

```sh
soffice --headless --convert-to odt --outdir . 你的檔案.md
```

實測匯入結果：`#` → 標題 1、`##` → 標題 2、`###` → 標題 3（大綱階層正確，可自動產生目錄）、
清單 → 清單、GFM 表格 → 真正的 Writer 表格、程式碼區塊 → 等寬段落。
但 LibreOffice 匯入後的預設樣式（Liberation/Noto、字級、行距、邊界 2cm）**不符合**規範，
且圖片只以「外部連結」方式參照（轉 PDF 會空白）、圖片 alt text 只是 `svg:title` 不會顯示，
所以用 `apply_format.py` 做後處理。

## YAML front matter（封面資訊）

md 開頭的 front matter 會由 `render_mermaid.py` 產生封面與 `# 目錄`／`# 圖目錄`／`# 表目錄`
佔位標題（中英文鍵都支援，清單欄位以「、」連接）：

封面由上到下（只顯示課程名、專題名稱、組員、指導教授、日期）：

| YAML 鍵 | 封面顯示 | 樣式 |
| --- | --- | --- |
| `課程名` / `課程名稱` / `course` | 課程名文字（無標籤） | `CoverCourse` 18pt 置中 |
| （固定 5 行空白行距 `COVER_COURSE_GAP`） | 空白段落 | `CoverBlank` 16pt |
| `專案名` / `專題名稱` / `題目` / `title` | 專題名稱（大字、無標籤） | `CoverHeading` 28pt 粗體置中 |
| （空一行） | 空白段落 | `CoverBlank` |
| `組員` / `members`（list） | `組員：A、B、C` | `CoverInfo` 16pt 置中 |
| `指導教授` / `指導老師` / `teacher` | `指導教授：…` | `CoverInfo` 16pt 置中 |
| （`COVER_DATE_GAP`=12 行空白，把日期推到頁底） | 空白段落 | `CoverBlank` |
| `日期` / `date` | 日期文字（無標籤） | `CoverDate` 16pt 粗體＋分散對齊（字距平均） |

- 只支援上述欄位；`組別`、`tags`（分類）、`title` 大標等不再顯示（`title` 僅在沒有
  `專案名`／`專題名稱` 時當專題名稱的備援）。
- 日期列用 `fo:text-align="justify"` + `fo:text-align-last="justify"`（LibreOffice 的
  分散對齊），單行也會撐滿版面、字距平均（對照規範附件一的日期排版）。
- 空白行由 `render_mermaid.py` 輸出全形空白段落（`COVER_BLANK`），`apply_format.py`
  轉成 `CoverBlank` 樣式；要調整間距改 `COVER_COURSE_GAP` / `COVER_DATE_GAP`。

## 目錄／圖目錄／表目錄（`insert_indexes.py`，UNO 自動插入）

- `render_mermaid.py` 依 YAML front matter 產生封面與 `# 目錄`、`# 圖目錄`、`# 表目錄`
  三個佔位標題（`apply_format.py` 會改成 `FrontPageTitle` 樣式的 `<text:p>`，不進大綱）。
- `build.sh` 在格式套用完後呼叫 `insert_indexes.py`：用 python3 的 UNO 綁定起一個
  獨立的 headless soffice（暫存 profile + 隨機 socket port，不影響已開的 GUI），在三個
  標題後各插入一個 Writer 索引，**三個都插入後才統一 `update()`**（否則先算好的頁碼會因
  後續索引佔頁而過期），存回 `.odt` 後再轉 PDF。
  - 目錄：`ContentIndex`，`CreateFromOutline=True`、收大綱層級 1～3。
  - 圖目錄／表目錄：`ContentIndex` 改用段落樣式收集（`CreateFromLevelParagraphStyles=True`、
    `LevelParagraphStyles` 指定 `FigureCaption` / `TableCaption`），所以圖說／表說段落
    `圖 X-Y　名稱`、`表 X-Y　名稱` 直接成為條目，不需要另外插入 Writer 的編號欄位。
  - 索引 `Title` 留空（標題由 md 的段落提供）；索引樣式 `Contents 1/2/3` 繼承 `Index`
    → `Standard`，所以字型仍是標楷體/Times New Roman 12pt、有點狀前導線與右對齊頁碼。
- 產出的 `.odt` 已填好條目與頁碼（Word/Writer 開起來就看得到）；若之後在 Writer 手動改
  內容，記得「工具 → 更新 → 全部更新」。
- 需要 `python3` 能 `import uno`（本機已可用）與 `soffice`。

## 頁碼分段（`apply_format.py`）

- 封面（`CoverHeading`）：`Standard` master page → 無頁尾（不顯示頁碼）
- 目錄／圖目錄／表目錄（`FrontPageTitle`）：`FrontMaster` → 大寫羅馬數字（I, II, III…）
- 內文第一章（`FirstChapter`，套在最後一個前置頁標題後的第一個 `Heading 1`）：
  `BodyMaster` + `style:page-number="1"` → 阿拉伯數字從 1 重新起算
- 沒有前置頁（md 沒有 title front matter）時維持單一 `Standard` master page＋頁碼

## 已套用的規範項目（`apply_format.py`）

- 紙張 A4（21 × 29.7 cm），上/下/左/右邊界 2.54 cm
- 中文字型「標楷體」、英文字型「Times New Roman」
- 標題 1：粗體 18pt、置中、前後段距 0、行高 3 倍（多行 3）、每章另起新頁
- 標題 2：粗體 16pt、靠左、前後段距 0、行距 1.5
- 標題 3：粗體 14pt、靠左、前後段距 0、行距 1.5
- 本文：12pt、前後段距 0、行距 1.5（左右對齊）
- 圖：圖片置中、圖號圖名（`圖 X-Y ...`）置於圖正下方並置中、`資料來源：` 段落靠左
- 表：表格置中、表號表名（`表 X-Y ...`）置於表正上方並置中
- 封面：`CoverCourse` 18pt 置中；`CoverHeading` 28pt 粗體置中（專題名稱）；
  `CoverInfo` 16pt 置中（組員／指導教授）；`CoverBlank` 16pt（空白行）；
  `CoverDate` 16pt 粗體＋分散對齊
- 公式行（含 `（式 X-Y）`）置中
- 圖片嵌入 ODT（`Pictures/`），不再依賴外部檔案
- 頁碼分段：封面不編頁、目錄/圖目錄/表目錄羅馬數字、內文阿拉伯數字從 1 起算
- 目錄／圖目錄／表目錄：由 `insert_indexes.py` 插入 Writer 索引並自動更新頁碼

## Markdown 撰寫慣例（給之後寫正式文件用）

- 章：`# 第一章 緒論`、節：`## 1-1 研究背景`、段次：`### 1-1-1 小標`
- 圖：圖片單獨一行、下一行寫 `圖 2-1 圖名`（才會被轉成圖說並置中）
- 表：表格上方單獨一行寫 `表 3-1 表名`
- 資料來源：`資料來源：...`
- 公式：行內含 `（式 3-1）`

## 任意 Markdown 的相容性（實測）

不是「任何 md 都照原意轉」。本腳本假設這是一份專研報告（封面在首個標題前、章 `#`、圖說 `圖 X-Y`、表說 `表 X-Y`、`資料來源：`、`（式 X-Y）`）。
用一般筆記風格的 md 測過，行為如下：

| Markdown 語法 | 結果 |
| --- | --- |
| `#` / `##` / `###` 標題、清單、巢狀清單、表格、程式碼區塊、連結、粗體、行內程式碼、引用區塊、水平線 | 正常轉成 Writer 對應元素 |
| 圖片（png/jpg/gif/bmp/svg/webp，相對路徑） | 自動嵌入 `Pictures/`；同檔多張圖會全部嵌入 |
| 外部圖片 URL（`https://...`） | 不會下載，會留在 ODT 當連結（可能顯示破圖） |
| YAML front matter（`--- title: ... ---`） | **不支援**，會被當文字轉成水平線＋標題，請避免 |
| 腳註 `[^1]` / `[^1]: 內容` | **不支援**，LibreOffice 匯入會誤判成圖片連結（腳本會警告並略過，不 crash）；要腳註請在 Writer 補 |
| 數學 `$x^2$`、`$$...$$` | 由 `apply_format.py` 轉成 ODT 內嵌公式物件（見「LaTeX 數學式」）；不認得的指令原樣輸出文字 |
| 行內 HTML（`<br>` 等） | 不保證支援 |
| 沒有封面、直接從 `# 第一章` 開始 | 可以，正常 1 頁起排，不會多空白頁（沒有 FrontPageTitle 時不插目錄索引，頁碼維持單一阿拉伯數字） |
| 每個 `#` 標題 | 會套用報告「標題 1」樣式（18pt 粗體置中）並強制另起新頁 |
| 第一個標題前的段落 | 一律被當封面（前 3 段 20pt 粗體置中、其餘 14pt 置中） |

## 仍需手動處理的項目（Markdown/範本無法自動完成）

1. **環境字型**：本機已安裝標楷體（`/usr/local/share/fonts/k/kaiu.ttf`，fontconfig 名稱 `DFKai-SB`），
   `apply_format.py` 的 `style:font-face` 宣告改為 `svg:font-family="DFKai-SB"`（樣式名稱仍為「標楷體」），
   所以 PDF 會嵌入 `DFKaiShu-SB-Estd-BF`、標楷體不再回退。英文仍回退為 Liberation Serif（需 Times New Roman 可安裝
   `ttf-mscorefonts-installer`；ODT 內宣告的名稱仍是 Times New Roman，在裝有該字型的 Word/LibreOffice 會正常呈現）。
2. **目錄 / 圖目錄 / 表目錄**：已由 `insert_indexes.py` 自動插入並更新頁碼；但若手動在
   Writer 修改內文，需「工具 → 更新 → 全部更新」重新計算頁碼（另：md 的 `## 參考資料`
   是 Heading 2，目錄會縮排在「附錄 B」底下；要用 `# 參考資料` 才會是同一層）。
3. **封面**：指導教授電子簽名、學年度與題目全名前後的全形空白、封面文字無法由 Markdown 精準控制版面，
   建議正式繳交前在 Writer/Word 微調封面。
4. **方程式**：md 的 `$$...$$`／`$...$` 會轉成 ODT 內嵌公式物件；若是純文字公式或需要自動編號，
   建議在 Writer 用「插入 → 公式」或 MathType 處理。
5. 摘要在 1 頁以內、關鍵詞 5 個以內為內容規定，需自行控管。

## 問題：
1. 你是怎麼區分 圖、表 例如「表 2-5 可行性分析結果綜合表」你怎麼知道他是表的標題，並把他設成表？
2. 文章不是有 style 嗎？就是heading 1 字體最大 h2次之，總共有哪些 styles?

**B. `apply_format.py` 定義與改寫的樣式**（第 126–190 行的 `styles` 字典）

|樣式名稱|用途|
|---|---|
|`Standard`|預設段落|
|`Text_20_body`|本文（左右對齊、12pt、行距 1.5）|
|`Heading`|標題基底（18pt 粗體）|
|`Heading_20_1`|標題 1（18pt 粗體、置中、行高 3 倍、另起新頁）|
|`Heading_20_2`|標題 2（16pt 粗體、靠左）|
|`Heading_20_3`|標題 3（14pt 粗體、靠左）|
|`Heading_20_4`～`Heading_20_6`|規範沒規定，沿用 12pt 粗體靠左|
|`FrontPageTitle`|目錄／圖目錄／表目錄標題（置中、不進大綱、`FrontMaster` 頁樣式＝羅馬數字頁碼；對應段落用 `<text:p>`）|
|`FirstChapter`|內文第一章（父樣式 `Heading_20_1`、`BodyMaster` 頁樣式、頁碼從 1 重新起算）|
|`Table_20_Heading` / `Table_20_Contents`|表格表頭／內容（置中、12pt）|
|`CoverCourse` / `CoverHeading` / `CoverInfo`|封面課程名（18pt 置中）／專題名稱（28pt 粗體置中）／一般欄位（16pt 置中）|
|`CoverBlank` / `CoverDate` / `CoverBold`|封面空白行（16pt）／日期列（16pt 粗體＋分散對齊）／專題名稱列（備用粗體）|
|`FigureHolder`|圖片所在段落（置中、與圖說同頁）|
|`FigureCaption`|圖說|
|`TableCaption`|表說|
|`SourceNote`|`資料來源：`|
|`Equation`|公式行|
|`Footer`|頁尾頁碼|
|`Bold` / `LeftNoJustify`|額外補的字元／段落樣式（粗體段落、粗體小標題不拉開字距）|