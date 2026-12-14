"""試験の手伝い: 土台の qa-html の check.mjs（確認ページ.py の qa_htmlの道具＝CI は QA_HTML_CHECK・窓は入った docs-kit）を確認ページに当てる 1 か所（tests/確認ページ・tests/初期設定 が読む）。

値の表（config/skill-values.json）に前の答えの命令（docs-kit.qa-html.prior_check_cmd）が在ると、check.mjs は照らした結果の無いページを
赤にする（「前の答えを照らした結果が無い」）。--run-prior でその命令（確認ページ/前の答え.py）を走らせてから照らす。
質問と回答は生成元の問いの会社・範囲・期間を持つ作り物の 3 タブ（答え済み 0）。HTML の字から範囲を推測しない。
"""
import importlib.util
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

根 = Path(__file__).resolve().parents[2]
_s = importlib.util.spec_from_file_location("確認ページ_道具の在り処", 根 / "確認ページ" / "確認ページ.py")
_口 = importlib.util.module_from_spec(_s)
_s.loader.exec_module(_口)


def 道具() -> str:
    """土台の check.mjs の path（無ければ ""）。"""
    try:
        return str(_口.qa_htmlの道具())
    except FileNotFoundError:
        return ""


在る = bool(道具() and shutil.which("node"))
無い訳 = "土台の qa-html の check.mjs（CI は QA_HTML_CHECK・窓は入った plugin docs-kit）か node が無い"


def 答えを照らす(答え: dict) -> subprocess.CompletedProcess:
    """答え（qa-html/2）を土台の答えの形の正本（check.mjs --answer）で照らす。"""
    return subprocess.run(["node", 道具(), "--answer", "-", "--json"], input=json.dumps(答え, ensure_ascii=False),
                          capture_output=True, text=True)
if str(根) not in sys.path:
    sys.path.insert(0, str(根))
from 初期設定 import 質問と回答 as _qa  # noqa: E402
def 当てる(f: Path, *足す: str, tmp: Path, 問い: list[dict]) -> subprocess.CompletedProcess:
    """生成元の問いを正規の3タブへ置き、前の答えの照合も実際の読取り口で回す。"""
    格子 = {_qa.Driveのタブ(t): [_qa.見出し(t)] for t in _qa.タブたち}
    for r in 問い:
        範囲 = _qa.範囲の字(r["範囲"] if isinstance(r["範囲"], str) else json.dumps(r["範囲"], ensure_ascii=False))
        if not 範囲 or not r["会社"]:
            raise ValueError("試験の生成元の問いに会社・範囲が必要")
        月ごと = "毎月" if r.get("月ごと") is True else "一度" if r.get("月ごと") is False else str(r.get("月ごと") or "")
        q = _qa.問い(r["問いの鍵"], r["会社"], _qa.月の形(r["支給月"]), r.get("聞いた日", ""), r["質問"], "",
                    仕事=r["仕事"], 月ごと=月ごと, 範囲=範囲)
        格子[_qa.Driveのタブ("問い")].append(_qa._行の値("問い", q))
    _qa.読む(格子)
    t = tmp / "質問と回答.json"
    t.write_text(json.dumps(格子, ensure_ascii=False), encoding="utf-8")
    # 命令は窓が打つ口（確認ページ.py の 土台の検査）と同じ 1 か所で組む。cwd は命令のパックの根（ページは tmp に置いたまま）
    命令 = _口.土台の検査の命令(str(f), {"env": {"PAYROLL_QA_ROWS": str(t)}}, 道具=道具())
    env = {**os.environ, "PAYROLL_PACK_DIR": str(tmp / "無いパックの場所")}   # 道具は値の表の repo の根から引く（環境に頼らない）
    for k in ("PAYROLL_QA_ROWS", "PAYROLL_QA_COMPANY", "PAYROLL_QA_MONTH"):
        env.pop(k, None)
    return subprocess.run([*命令["argv"], *足す], capture_output=True, text=True, env={**env, **命令["env"]}, cwd=命令["cwd"])


# ── LLM の代わり（試験だけ）: 作る の返した 問い から qa-html の型で html を書く ─────────
# 本番は LLM が雛形を読んで書く（作る は照らすだけ）。試験は作り物の問いで 作る の照らしを回すため、型の差し込みを機械で埋める。
def _e(x) -> str:
    from html import escape
    return escape(str(x), True)


def LLMの代わりに書く(口, 返し: dict, 入力: dict) -> str:
    """作る（html 無し）の返し → 1 枚の html。題・前書き・宛名は作り物の固定の字（中身は試験で見ない）。"""
    行たち = 返し["問い"]
    資料 = 口._読んだ資料(入力, 行たち)[0]
    資料の鍵 = {d["名"]: d["鍵"] for d in 資料}
    並び = sorted(行たち, key=lambda r: 口.まとまりたち.index(口.qa.まとまり(r)))
    箱たち, 見た = [], set()
    for 行 in 並び:
        鍵 = 口._鍵(str(行["問いの鍵"]).strip())
        g = 口.qa.まとまり(行)
        理由 = 口._理由(行)
        人 = [口._氏名(n, 入力.get("名たち")) for n in 口._写せる人(行)]
        札 = list(dict.fromkeys([*人, *口._字の並び(行.get("対象"))]))
        根 = "".join(f'<li data-doc="{資料の鍵.get(e["資料"], "")}" data-where="{_e(e["場所"])}"><b>{_e(e["資料"])}</b>・{_e(e["場所"])}'
                    + (f'<span class="quote">{_e(e["原文"])}</span>' if e["原文"] else "") + "</li>" for e in 口._根拠(行))
        切 = "".join(f'<figure class="clip" data-doc="{資料の鍵.get(str(c.get("資料", "")).strip(), "")}" '
                    f'data-shows="{_e(" ".join(口._氏名(n, 入力.get("名たち")) for n in 口._字の並び(c.get("写っている人"), r"[、,\n]")))}">'
                    f'<img src="{_e(c["画像"])}" alt="{_e(c.get("写っている事", ""))}"><figcaption>{_e(c.get("場所", ""))}</figcaption></figure>'
                    for c in 行.get("切り抜き") or [])
        読み = "<br>".join(_e(x) for x in 口._字の並び(行.get("AIの読み"), r"\n"))
        くわ = "<br>".join(_e(x) for x in 口._くわしく(行))
        選 = []
        for j, o in enumerate(口._選択肢(行)):
            小 = (f'<small class="chg">{_e(o["変わる事"])}</small>' if o["変わる事"] else "") + (f"<small>{_e(o['添え書き'])}</small>" if o["添え書き"] else "")
            選.append(f'<label class="opt"><input type="radio" name="{鍵}" value="{o["鍵"]}"{" required" if j == 0 else ""}'
                     f'{" data-supp=\"need\"" if o.get("要る") else ""}><span><b>{_e(o["見出し"])}</b>{小}</span></label>')
        箱たち.append("\n".join(x for x in [
            f'<fieldset class="q" data-qkey="{鍵}" data-qlabel="{_e(行["質問"])}" data-kind="{口._形(行)}" data-group="{g}">',
            f'<p class="glead">{"今月の計算には関係しません。起きた時の決め方を先に伺います。" if g == "later" else "作り物のまとまりの 1 行です"}</p>' if g not in 見た else "",
            '<p class="about">' + "".join(f'<span class="who">{_e(x)}</span>' if x in 人 else f"<span>{_e(x)}</span>" for x in 札) + "</p>",
            f"<legend>{_e(str(行['質問']).strip())}</legend>",
            f'<p class="why" data-why="{理由}">{口.理由の文[理由]}</p>',
            f'<p class="reading">{読み}</p>' if 読み else "",
            f'<div class="known" data-docs="{" ".join(資料の鍵[n] for n in 口._資料の名たち(行))}">'
            + "<br>".join(_e(x) for x in 口._分かっている事(行)) + "</div>",
            f'<ul class="evidence">{根}</ul>' if 根 else "",
            f'<div class="clips">{切}</div>' if 切 else "",
            f'<details class="more"><summary>くわしく</summary>{くわ}</details>',
            '<div class="opts">', *選, '<p class="or">または</p>',
            f'<label class="opt"><input type="radio" name="{鍵}" value="{口.分からない}"><span><b>分からない・確かめてから答える</b></span></label>',
            "</div>",
            f'<div class="supp"><label for="supp_{鍵}">ひとこと（なくても大丈夫です）</label><textarea id="supp_{鍵}" name="supp_{鍵}" rows="2"></textarea></div>',
            "</fieldset>"] if x))
        見た.add(g)
    資料の行 = "".join(
        f'<li data-doc="{d["鍵"]}" data-url="{_e(d["url"])}"><a href="{_e(d["url"])}">{_e(d["字"])}</a></li>' if d.get("url")
        else f'<li data-doc="{d["鍵"]}" data-url="" data-no-url="{_e(d.get("no_url") or "")}">{_e(d["字"])}</li>' for d in 資料)
    import re
    t = re.sub(r"^<!doctype html>\n<!--.*?-->\n", "<!doctype html>\n", 口.雛形を読む(), count=1, flags=re.S)
    t = re.sub(r"<title>\{\{[^}]*\}\}</title>", "<title>作り物の確認</title>", t, count=1)
    t = re.sub(r'<body data-dest="\{\{[^}]*\}\}" style="--brand:#[0-9a-fA-F]{6}">', f'<body data-dest="{口.宛先}" style="--brand:#0f6e66">', t, count=1)
    頭 = ('<header class="top">\n  <p class="to">ご担当者様</p>\n  <h1>作り物の確認</h1>\n  <p class="lead">答えていただいた内容で計算します。</p>\n'
         f'  <div class="docs"><h2>読んだ資料（この中から聞いています）</h2>\n  <ul>{資料の行}</ul>\n  <p>リンクは新しいタブで開きます。</p></div>\n'
         '  <p class="hold">答えが届くまで、この点は確定せずにお待ちします。</p>\n  <div class="box">分かる所からお答えください。</div>\n</header>')
    t = re.sub(r'<header class="top">.*?</header>', lambda _: 頭, t, count=1, flags=re.S)
    t = re.sub(r'(<input type="hidden" name="__版__" value=")\{\{[^}]*\}\}(">)', lambda m: m.group(1) + 返し["版の字"] + m.group(2), t, count=1)
    印 = '<input type="hidden" name="__受付番号__" value="">\n'
    前, 後 = t.split(印, 1)
    t = 前 + 印 + "\n" + "\n\n".join(箱たち) + "\n\n" + 後[後.index('<fieldset class="q free"'):]
    t = re.sub(r'(<p class="next">)\{\{[^}]*\}\}(</p>)', r"\1いただいた答えで計算します。\2", t, count=1)
    assert "{{" not in t, re.findall(r"{{[^}]*}}", t)[:3]
    return t


def 二段で作る(口, 入力: dict) -> dict:
    """作る を html 無しで呼び（問い・版の字）、LLM の代わりに html を書いて、html つきでもう 1 度呼ぶ。1 段目が赤ならそのまま返す。
    名たち が無い入力には、殻の代わりに問いの人の NO ごとの作り物の名を渡す（名の無い NO は 作る が赤にする）。"""
    if "名たち" not in 入力:
        入力 = {**入力, "名たち": {n: f"作り物の人{n}" for 行 in (入力.get("問い") or []) if isinstance(行, dict) for n in _qa.問いの人(行)}}
    一 = 口.作る(入力)
    if 一.get("赤"):
        return 一
    return 口.作る({**入力, "html": LLMの代わりに書く(口, 一, 入力)})
