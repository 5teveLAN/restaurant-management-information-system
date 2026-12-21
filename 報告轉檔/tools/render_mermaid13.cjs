#!/usr/bin/env node
// 用 mermaid 13 + puppeteer 渲染單張圖成 PNG（給 render_mermaid.py 的 sequenceDiagram / usecase 用）。
//
// mermaid-cli (mmdc) 12.2.0 內建的 mermaid 12.2.0 在 sequenceDiagram 的 participant/message/note
// 標籤不支援 HTML 標籤（`<u>...</u>` 會被跳脫成字面文字）；mermaid 13 才支援。另外 use case 圖
// （usecase）在 mermaid 13 才有 `usecase` 關鍵字（mermaid 12 只認 usecase-beta、沒有新語法），
// actor 也畫成 UML 小人。其他圖種仍由 mmdc 12.2.0 渲染。
//
// 用法: node render_mermaid13.cjs <in.mmd> <out.png> <mermaid-config.json> <puppeteer-config.json> [scale] [bg]
const fs = require('fs');
const path = require('path');

const [, , inFile, outFile, cfgFile, pupFile, scaleArg, bgArg] = process.argv;
if (!inFile || !outFile || !cfgFile || !pupFile) {
  console.error('usage: render_mermaid13.cjs <in.mmd> <out.png> <config.json> <puppeteer.json> [scale] [bg]');
  process.exit(2);
}
const scale = Number(scaleArg || 3);
const bg = bgArg || 'white';
const TOOLS = __dirname;
const puppeteer = require(path.join(TOOLS, 'node_modules', 'puppeteer'));
const mermaidJs = path.join(TOOLS, 'node_modules', 'mermaid', 'dist', 'mermaid.min.js');

const cfg = JSON.parse(fs.readFileSync(cfgFile, 'utf8'));
// mermaid 13 把 v12 的 default 主題改名為 classic；沿用 v12 的配色/外觀才和其他 mmdc 12 畫的圖一致
if (cfg.theme === 'default') cfg.theme = 'classic';
else if (cfg.theme === 'dark') cfg.theme = 'classic-dark';
const pup = JSON.parse(fs.readFileSync(pupFile, 'utf8'));
const src = fs.readFileSync(inFile, 'utf8');

(async () => {
  const browser = await puppeteer.launch({
    executablePath: pup.executablePath,
    args: pup.args || [],
  });
  try {
    const page = await browser.newPage();
    await page.setViewport({ width: 1600, height: 1200, deviceScaleFactor: scale });
    await page.setContent(
      `<!doctype html><html><head><meta charset="utf-8"><style>` +
        `html,body{margin:0;padding:0;background:${bg};}` +
        `#c{display:inline-block;}` +
        `</style></head><body><div id="c"></div></body></html>`
    );
    await page.addScriptTag({ path: mermaidJs });
    const info = await page.evaluate(
      async ({ src, cfg, bg }) => {
        try {
          mermaid.initialize({ startOnLoad: false, ...cfg });
          const { svg, bindFunctions } = await mermaid.render('mmd', src);
          const c = document.getElementById('c');
          c.innerHTML = svg;
          if (bindFunctions) bindFunctions(c);
          if (document.fonts && document.fonts.ready) await document.fonts.ready;
          const el = c.querySelector('svg');
          el.style.display = 'block';
          el.style.backgroundColor = bg;
          const r = el.getBoundingClientRect();
          return { ok: true, w: Math.ceil(r.width), h: Math.ceil(r.height) };
        } catch (e) {
          return { ok: false, err: String((e && e.stack) || e) };
        }
      },
      { src, cfg, bg }
    );
    if (!info.ok) {
      console.error(info.err);
      process.exit(1);
    }
    await page.setViewport({
      width: Math.max(100, info.w + 20),
      height: Math.max(100, info.h + 20),
      deviceScaleFactor: scale,
    });
    const el = await page.$('#c svg');
    await el.screenshot({ path: outFile, type: 'png' });
    console.error(`rendered ${info.w}x${info.h} @${scale}x`);
  } finally {
    await browser.close();
  }
})().catch((e) => {
  console.error(e);
  process.exit(1);
});
