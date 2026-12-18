// MVP の物差し — mvp/index.html を本番の表（A・B・C）の写しで開き、全員×月の勤怠の集計と給与・賞与の額を控える。
// 直す前の画面で控えを取り、直した後の画面でもう一度取って 照らす で比べる（額の違いを全部説明できるまで main へ入れない）。
//
// 使い方:
//   node 道具/MVPの物差し.mjs 控える <表の写し.json> <画面.html> <控え.json>
//   node 道具/MVPの物差し.mjs 照らす <前の控え.json> <後の控え.json>
//
// 表の写し.json は {A:{id,tabs:{タブ:[[...]]}},B:{...},C:{...}}（読むだけの口で読んだ物）。写しと控えは顧客の物なので
// repo の外（/tmp/utc-work の下）に置く。画面は Google Sheets を get_values で読むだけにし、ほかの道具を呼べば止める（書かない）。
import fs from "node:fs";
import path from "node:path";
import { createRequire } from "node:module";
const require = createRequire(import.meta.url);
const { chromium } = require("playwright");

const [cmd, ...args] = process.argv.slice(2);

function cellRange(range) {
  // 'タブ'!A1:Z20000 の形だけを受ける（画面が読む形）
  const m = /^'((?:[^']|'')+)'!([A-Z]+)(\d+):([A-Z]+)(\d+)$/.exec(range);
  if (!m) throw new Error("読めない範囲の形: " + range);
  const colN = s => [...s].reduce((n, ch) => n * 26 + ch.charCodeAt(0) - 64, 0);
  return { tab: m[1].replace(/''/g, "'"), c0: colN(m[2]) - 1, r0: +m[3] - 1, c1: colN(m[4]) - 1, r1: +m[5] - 1 };
}

async function hikae(srcPath, htmlPath, outPath) {
  const src = JSON.parse(fs.readFileSync(srcPath, "utf8"));
  const browser = await chromium.launch();
  const page = await browser.newPage();
  const bad = [];
  page.on("pageerror", e => bad.push(String(e)));
  await page.exposeFunction("__mono_get", range_sid => {
    const { sid, range } = JSON.parse(range_sid);
    const sh = Object.values(src).find(x => x.id === sid);
    if (!sh) return JSON.stringify({ err: "知らないシート" });
    const r = cellRange(range), g = sh.tabs[r.tab];
    if (!g) return JSON.stringify({ err: "無いタブ " + r.tab });
    const vals = g.slice(r.r0, r.r1 + 1).map(row => row.slice(r.c0, r.c1 + 1));
    while (vals.length && vals[vals.length - 1].every(v => v === "")) vals.pop();
    return JSON.stringify({ values: vals.map(row => { const x = row.slice(); while (x.length && x[x.length - 1] === "") x.pop(); return x; }) });
  });
  const places = { A: { id: src.A.id }, B: { id: src.B.id }, cos: [{ id: src.C.id }] };
  await page.addInitScript(pl => {
    localStorage.setItem("kyuyo-mvp-places", JSON.stringify(pl));
    window.__monoCalls = [];
    window.claude = { use: async k => k === "mcp" ? {
      callTool: async (srv, tool, input) => {
        window.__monoCalls.push(tool);
        if (tool !== "get_values") throw new Error("物差しは読むだけ（" + tool + " は呼ばない）");
        const j = JSON.parse(await window.__mono_get(JSON.stringify({ sid: input.spreadsheetId, range: input.range })));
        if (j.err) return { isError: true, content: [{ type: "text", text: j.err }] };
        return { content: [{ type: "text", text: JSON.stringify({ range: input.range, values: j.values }) }] };
      } } : null };
  }, places);
  await page.goto("file://" + path.resolve(htmlPath));
  await page.waitForFunction(() => typeof sync !== "undefined" && (sync.mode === "sheet" || /読めませんでした/.test(sync.line || "")), null, { timeout: 60000 });
  const out = await page.evaluate(async () => {
    if (sync.mode !== "sheet") return { err: sync.line };
    await kLoad("cache"); await yLoad(); K.dict = kBody("t1");
    const tabMonths = t => { const g = DBX.C && DBX.C[t]; return Array.isArray(g) ? g.flat().map(String).filter(v => /^\d{4}-\d{2}$/.test(v)) : []; };
    const months = [...new Set([...kMonths(), ...tabMonths(TC.close), ...tabMonths(TC.pay)])].filter(m => /^\d{4}-\d{2}$/.test(m)).sort();
    const rnd = x => x == null ? null : x;
    const res = {};
    for (const m of months) {
      st.month = m; K.ver++; kCompute(true);
      for (const c of kContracts()) {
        const R = K.res[c.k] || {};
        const row = { who: c.who, k: c.k, closed: kClosed(c.k), state: R.state ?? null, S: R.S || null, why: R.why || null };
        if (c.pid) {
          let P = null, B = null;
          try { P = yCalc(c, { closing: true }); } catch (e) { P = { err: String(e.message || e) }; }
          try { B = yBonus(c); } catch (e) { B = { err: String(e.message || e) }; }
          const pick = p => p && { err: p.err, gross: rnd(p.gross), ded: rnd(p.ded), net: rnd(p.net), si: rnd(p.si), tax: rnd(p.tax), jt: rnd(p.jt),
            lines: (p.lines || []).map(l => [l.grp, l.key || l.name, l.amt]), stop: p.stop || [], warn: p.warn || [] };
          row.pay = pick(P); row.bonus = pick(B);
        }
        res[m + "|" + c.k] = row;
      }
    }
    /* 何も直さずに月を回しただけで C へ書く行が出たら、書き戻しの誤り（引き継いだ値を書き戻す等） */
    const last = months[months.length - 1] || st.month, [yy, mm] = last.split("-").map(Number);
    st.month = new Date(Date.UTC(yy, mm, 1)).toISOString().slice(0, 7); /* 次の月へ移っただけでも書かない */
    const now = dbxMark(st), w = dbxDiffRows(DBX.last.map, now.map, DBX.last.arch, now.arch, "照らし", st.companyId, {});
    const writes = Object.entries(w).flatMap(([t, rows]) => rows.map(r => t + ": " + r.slice(0, 5).join(" ")));
    return { months, res, writes, calls: [...new Set(window.__monoCalls)] };
  });
  out.pageErrors = bad;
  await browser.close();
  if (out.err) throw new Error("画面が表を読めない: " + out.err);
  fs.writeFileSync(outPath, JSON.stringify(out, null, 1));
  const n = Object.keys(out.res).length, paid = Object.values(out.res).filter(r => r.pay && !r.pay.stop.length).length;
  console.log(`控えた: 月 ${out.months.length}・人×月 ${n}・額が出た ${paid}・画面の誤り ${bad.length}・直さずに書く行 ${out.writes.length}・呼んだ道具 ${out.calls.join(",")}`);
  if (bad.length || out.writes.length) { [...bad, ...out.writes].slice(0, 20).forEach(x => console.log("  " + x)); process.exitCode = 1; }
}

function terasu(aPath, bPath) {
  const a = JSON.parse(fs.readFileSync(aPath, "utf8")).res, b = JSON.parse(fs.readFileSync(bPath, "utf8")).res;
  const keys = [...new Set([...Object.keys(a), ...Object.keys(b)])].sort();
  let diff = 0;
  for (const k of keys) {
    const x = JSON.stringify(a[k] ?? null), y = JSON.stringify(b[k] ?? null);
    if (x === y) continue;
    diff++;
    const pa = a[k] || {}, pb = b[k] || {};
    const parts = [];
    for (const f of ["closed", "state", "S", "why", "pay", "bonus"]) if (JSON.stringify(pa[f] ?? null) !== JSON.stringify(pb[f] ?? null)) parts.push(f);
    console.log("違う " + k + " : " + parts.join("・"));
    for (const f of parts) { console.log("  前 " + f + " " + JSON.stringify(pa[f] ?? null)); console.log("  後 " + f + " " + JSON.stringify(pb[f] ?? null)); }
  }
  console.log(`照らした: ${keys.length} 件・違う ${diff} 件`);
  process.exitCode = diff ? 1 : 0;
}

if (cmd === "控える" && args.length === 3) await hikae(...args);
else if (cmd === "照らす" && args.length === 2) terasu(...args);
else { console.error("使い方: node 道具/MVPの物差し.mjs 控える <表の写し.json> <画面.html> <控え.json> | 照らす <前.json> <後.json>"); process.exit(2); }
