"""確認ページ — 質問と回答の行から、配る用の 1 枚の自己完結 HTML と、その名・置き場・貼り戻し・管理表の 1 行を返す。

正本は質問と回答。確認ページは道具が起こす表示と配る用の写し（置き場と名の形の正本は 初期設定/型.json の 木・名の形）。
HTML は qa-html の 1 つの型（土台 docs-kit の skill qa-html の型。repo に写さず、入った docs-kit の check.mjs の `--template` で毎回読む）で起こし、
答えは型の答えの形 qa-html/2（問いの鍵・版・受付番号）で受けて、鍵で質問と回答の行へ戻す。
この道具は Drive を開かない。問いの一覧を受けて文字列を返すだけで、置くのは窓（環境の口）。
返す HTML は外へ通信しない（外の script・style・画像・fetch を持たない）。
"""
from __future__ import annotations

from html.parser import HTMLParser
import html as html_lib
import datetime as _dt
import functools
import hashlib
import importlib.util
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path
from types import SimpleNamespace

ここ = Path(__file__).resolve().parent
根 = ここ.parent
if str(根) not in sys.path:
    sys.path.insert(0, str(根))
import 口の引数  # noqa: E402  (使い方の誤りは終わりの値 64)


def _読み込む(名: str, path: Path):
    s = importlib.util.spec_from_file_location(名, path)
    m = importlib.util.module_from_spec(s)
    sys.modules[名] = m   # dataclass は自分の module を sys.modules から引く
    s.loader.exec_module(m)
    return m


段 = _読み込む("確認ページ_段の解決", 根 / "初期設定" / "段の解決.py")
# 名を照らす前に揃える 1 か所（月次/台帳の形.py の 名の字＝NFC）。月次/__init__.py・届いた物.py と同じ名で読む（写さない・2 つ持たない）
_名の字 = (sys.modules.get("月次_台帳の形") or _読み込む("月次_台帳の形", 根 / "月次" / "台帳の形.py")).名の字
型 = _読み込む("確認ページ_型の口", 根 / "初期設定" / "型の口.py")
from 管理表 import 管理表 as _表  # noqa: E402  (管理表の書く口・状況の字の正本＝管理表/型.json の 値の役。拒む も 1 つ)
会社を引く = _表.会社を引く   # 会社の一覧から顧客ID を引く 1 か所（振らない・引けなければ拒む）
表 = _表   # 管理表の口（ほかの file から状況の字を引く名）
qa = _読み込む("確認ページ_質問と回答", 根 / "初期設定" / "質問と回答.py")   # 質問と回答（3 タブ）と 答えの原本 を書く口の正本
from 初期設定 import 種  # noqa: E402  (問いの輪の部品の正本＝範囲・寄るか・状態)

from 芯 import 支給月の字  # noqa: E402  (支給月の字の読み書きの正本)
from 芯 import 暦  # noqa: E402  (締めた期間の式を 1 か所に)



class 道具が無い(FileNotFoundError):
    """土台の qa-html の check.mjs か node が、この機械に入っていない（入れれば通る）。

    入っているのに壊れている（QA_HTML_CHECK の file が無い・入った docs-kit が 2 つに割れる・古い check.mjs）とは分ける＝
    呼ぶ側は「入れれば通る」と知らせ、壊れている時は止める。"""


def qa_htmlの道具() -> Path:
    """土台の qa-html の check.mjs の path（型・検査・答えの形の正本・写さず直に読む＝土台の qa-html の SKILL.md §配り方）。

    環境の QA_HTML_CHECK があればその file（入れた版と別の check.mjs で照らす時に人が手で渡す口・CI は渡さない）。無ければ Claude Code の台帳
    （<CLAUDE_CONFIG_DIR か ~/.claude>/plugins/installed_plugins.json）の docs-kit の installPath（今入っている 1 つ）。
    plugin の cache の「新しい物」は拾わない。見つからない・2 つに割れる時は止める（別の版の型で起こさない）。
    """
    env = os.environ.get("QA_HTML_CHECK", "")
    if env:
        if Path(env).is_file():
            return Path(env)
        raise FileNotFoundError(f"QA_HTML_CHECK の file が無い: {env}")
    台帳 = Path(os.environ.get("CLAUDE_CONFIG_DIR") or Path.home() / ".claude") / "plugins" / "installed_plugins.json"
    try:
        入った = json.loads(台帳.read_text(encoding="utf-8")).get("plugins") or {}
    except (OSError, ValueError, AttributeError):
        入った = {}
    在る = sorted({str(Path(行["installPath"]) / "skills" / "qa-html" / "check.mjs")
                 for 名, 行たち in 入った.items() if str(名).split("@")[0] == "docs-kit"
                 for 行 in (行たち if isinstance(行たち, list) else []) if isinstance(行, dict) and 行.get("installPath")})
    在る = [p for p in 在る if Path(p).is_file()]
    if len(在る) == 1:
        return Path(在る[0])
    if 在る:
        raise FileNotFoundError(f"入った docs-kit が {len(在る)} つに割れている（どれの型か決まらない）: {在る}")
    raise 道具が無い("土台の qa-html の検査（plugin docs-kit の skills/qa-html/check.mjs）が見つからない。"
                            "窓は plugin docs-kit を入れる（別の check.mjs で照らす時は QA_HTML_CHECK にその path を渡す・型の写しは repo に置かない）")


@functools.lru_cache(maxsize=None)
def _型を読む(道具: str) -> str:
    node = shutil.which("node")
    if not node:
        raise 道具が無い("node が無く、土台の qa-html の型を読めない（check.mjs --template）")
    p = subprocess.run([node, 道具, "--template"], capture_output=True, text=True, timeout=60)
    if p.returncode != 0 or "<!--qa:css-->" not in p.stdout:
        raise ValueError(f"土台の check.mjs が型を返さない（--template を知らない古い docs-kit か壊れた）: {道具}: {p.stderr.strip()[-200:]}")
    return p.stdout


# 作った枚を土台の検査（check.mjs の checkQa・上限〔問いの字数ほか〕と決まりの正本）に当てる口。前の答えの照らし
# （値の表の prior_check_cmd）は配る段（check.mjs --run-prior）の仕事＝ここでは値の表からその 1 つだけ外して当てる
_型の検査の命令 = r"""
import { pathToFileURL } from "node:url";
import { readFileSync } from "node:fs";
const { QA_CHECK_TOOL: 道具, QA_CHECK_VALUES: 値の表 } = process.env;   // argv で渡すと check.mjs が自分を CLI と取る
const m = await import(pathToFileURL(道具).href);
const v = m.loadValues({ explicit: 値の表 });
if (v.company) delete v.company.prior_check_cmd;
const 枚たち = JSON.parse(readFileSync(0, "utf8"));
console.log(JSON.stringify(枚たち.map((h) => m.checkQa(h, { values: v }).red)));
"""


def 型の検査(htmls: list[str]) -> list[list[str]]:
    """作った枚ごとの土台の検査の赤（check.mjs の checkQa・値の表 config/skill-values.json の上限と文）。字数などの上限を
    このパックに写さず、型の正本で照らす（決まりの外の問いは配る前に止まる）。node が無い・検査が走らない時は止める。"""
    node = shutil.which("node")
    if not node:
        raise 道具が無い("node が無く、作った確認ページを土台の qa-html の検査（check.mjs）に当てられない")
    env = {**os.environ, "QA_CHECK_TOOL": str(qa_htmlの道具()), "QA_CHECK_VALUES": str(根 / "config" / "skill-values.json")}
    p = subprocess.run([node, "--input-type=module", "-e", _型の検査の命令], env=env,
                       input=json.dumps(htmls, ensure_ascii=False), capture_output=True, text=True, timeout=120)
    try:
        赤たち = json.loads(p.stdout)
    except ValueError:
        赤たち = None
    if p.returncode != 0 or not isinstance(赤たち, list) or len(赤たち) != len(htmls):
        raise ValueError(f"土台の check.mjs で作った確認ページを照らせない（checkQa・loadValues を持たない古い docs-kit か壊れた）: {p.stderr.strip()[-300:]}")
    return 赤たち


# 問いの行を土台の検査（check.mjs の checkQaJson＝Artifact 型へ渡す問いの JSON の口）に 1 問 1 枚で当てる口。
# 問いの字数・1 問に 2 つ・数を書かせる形・内部の言葉など、問いの決まりの正本は check.mjs の 1 か所（ここに写さない）。
# 枚の外側（宛名・件名・読んだ資料の一覧・答えるまでの扱い）は作る の仕事＝ここでは問いの赤だけを拾う
_問いの型の検査の命令 = r"""
import { pathToFileURL } from "node:url";
import { readFileSync } from "node:fs";
const { QA_CHECK_TOOL: 道具, QA_CHECK_VALUES: 値の表 } = process.env;
const m = await import(pathToFileURL(道具).href);
const v = m.loadValues({ explicit: 値の表 });
if (v.company) delete v.company.prior_check_cmd;
const 後 = v.company?.later_lead ?? m.RULES.later_lead;
const 問いたち = JSON.parse(readFileSync(0, "utf8"));
console.log(JSON.stringify(問いたち.map(({ docs, q }) =>
  m.checkQaJson({ dest: "artifact", docs, questions: [{ ...q, glead: q.group === "later" ? 後 : "-" }] }, { values: v }).red)));
"""

# 土台の検査の赤のうち、問いの中身の赤（問いの鍵で始まる物と、問いの字に当たった言葉の赤）。枚の外側の赤は拾わない
_問いの赤の頭 = re.compile(r"^(?:問い [A-Za-z0-9_]+[: ]|内部の言葉「|「|番号「)")


def _写せる人(行: dict) -> list[str]:
    """ページに出す問いの人（who）と、切り抜きに写ってよい人。person（問いの人が 1 人）の時だけその NO・ほかは無し。"""
    return qa.問いの人(行) if qa.まとまり(行) == "person" else []


def _氏名(no: str, 人の名: dict | None) -> str:
    """問いの人の NO → ページに出す氏名（名たち＝{NO: 氏名}・殻が Drive の原本から引いて渡す）。名が無ければ NO のまま
    （ページに NO を出さないよう、作る段の 問いの検査 が名の無い NO を赤にする）。"""
    return str((人の名 or {}).get(no) or (人の名 or {}).get(str(no).strip()) or no).strip()


def _問いのjson(行: dict, 人の名: dict | None = None) -> dict:
    """問いの行 → check.mjs の readJson の問い 1 つ（と、その問いが指す読んだ資料の一覧）。字は 作る がページに出す字と同じ読み口で取る。"""
    名たち = list(dict.fromkeys([*_資料の名たち(行), *(e["資料"] for e in _根拠(行)),
                                 *(str(c.get("資料", "")).strip() for c in (行.get("切り抜き") or []))]))
    鍵 = {名: f"d{i}" for i, 名 in enumerate(名たち, 1)}
    人 = [_氏名(n, 人の名) for n in _写せる人(行)]
    return {
        "docs": [{"key": 鍵[n], "name": n, "no_url": "問いの検査では見ない"} for n in 名たち],
        "q": {
            "key": _鍵(str(行.get("問いの鍵", "")).strip() or "q"),
            "kind": _形(行), "group": qa.まとまり(行),
            "question": str(行.get("質問", "")).strip(),
            "known": _分かっている事(行), "docs": [鍵[n] for n in _資料の名たち(行)],
            "about": list(dict.fromkeys([*人, *(_氏名(n, 人の名) for n in _字の並び(行.get("対象")))])), "who": 人, "why": _理由(行), "more": "\n".join(_くわしく(行)),
            "reading": "\n".join(_字の並び(行.get("AIの読み"), r"\n")),
            "evidence": [{"doc": 鍵[e["資料"]], "where": e["場所"], "quote": e["原文"]} for e in _根拠(行)],
            "clips": [{"doc": 鍵.get(str(c.get("資料", "")).strip()), "src": c.get("画像"), "alt": str(c.get("写っている事", "")),
                       "shows": [_氏名(n, 人の名) for n in _字の並び(c.get("写っている人"), r"[、,\n]")], "caption": ""} for c in (行.get("切り抜き") or [])],
            "options": [{"value": o["鍵"], "label": o["見出し"], "detail": o["添え書き"], "change": o["変わる事"],
                         **({"supp": "need"} if o.get("要る") else {})} for o in _選択肢(行)],
        },
    }


def 問いの型の検査(行たち: list[dict], 人の名: dict | None = None) -> list[list[str]]:
    """問いの行ごとの土台の検査の赤（問いの中身の赤だけ・頭の「問い <鍵>: 」は外す）。決まりは check.mjs の 1 か所。
    node が無い・検査が走らない時は止める（作る段の 型の検査 と同じ）。"""
    if not 行たち:
        return []
    node = shutil.which("node")
    if not node:
        raise 道具が無い("node が無く、問いを土台の qa-html の検査（check.mjs）に当てられない")
    env = {**os.environ, "QA_CHECK_TOOL": str(qa_htmlの道具()), "QA_CHECK_VALUES": str(根 / "config" / "skill-values.json")}
    p = subprocess.run([node, "--input-type=module", "-e", _問いの型の検査の命令], env=env,
                       input=json.dumps([_問いのjson(行, 人の名) for 行 in 行たち], ensure_ascii=False),
                       capture_output=True, text=True, timeout=120)
    try:
        赤たち = json.loads(p.stdout)
    except ValueError:
        赤たち = None
    if p.returncode != 0 or not isinstance(赤たち, list) or len(赤たち) != len(行たち):
        raise ValueError(f"土台の check.mjs で問いを照らせない（checkQaJson・loadValues を持たない古い docs-kit か壊れた）: {p.stderr.strip()[-300:]}")
    return [[re.sub(r"^問い [A-Za-z0-9_]+: ", "", x) for x in 赤 if _問いの赤の頭.match(x)] for 赤 in 赤たち]


# 配る前の照らし（check.mjs の CLI・前の答えも照らす）の命令を組む 1 か所。check.mjs は値の表（config/skill-values.json）を
# 明示が無いと ページの dir → 今の dir の上へ探す＝ページが窓の scratchpad に在ると打った dir で表が変わり、なぜ聞くかの文
# （パックの文か土台の既定か）と前の答えの命令の有無が変わる。ここで表をパックの根の 1 つに決めて渡し、どこから打っても同じに照らす
_前の答えの変数 = ("PAYROLL_QA_ROWS", "PAYROLL_QA_COMPANY")


def 土台の検査の命令(file: str, 表: dict, *, 道具: str, node: str = "node") -> dict:
    """配る前に 1 枚を照らす命令（argv・cwd・足す環境の変数）。表 は 確認ページ/前の答えの表を置く.py の標準出力そのもの
    （{"values", "env": {PAYROLL_QA_ROWS, PAYROLL_QA_COMPANY}}）か、それを書いた file の path。値の表は表の values でも今の dir でもなく、いつも
    このパックの根の config/skill-values.json（前の答えの命令は check.mjs がその根で走らせる）。前の答えの表が無ければ止める
    （照らした結果の無いページは check.mjs が赤にする＝前の答え抜きで照らす道を持たない）。"""
    if isinstance(表, (str, Path)) and str(表).strip():
        try:
            表 = json.loads(Path(表).read_text(encoding="utf-8"))
        except (OSError, ValueError) as e:
            raise ValueError(f"表 の file を読めない（前の答えの表を置く.py の標準出力を書いた file）: {表}: {e}") from e
    値 = 表.get("env") if isinstance(表, dict) else None
    if not isinstance(値, dict) or not str(値.get("PAYROLL_QA_ROWS") or "").strip():
        raise ValueError("表 に env.PAYROLL_QA_ROWS が無い（確認ページ/前の答えの表を置く.py の標準出力をそのまま渡す）")
    余り = sorted(set(値) - set(_前の答えの変数))
    if 余り:
        raise ValueError(f"表 の env に知らない変数: {余り}（{'・'.join(_前の答えの変数)} だけ）")
    if not str(file or "").strip():
        raise ValueError("file（照らす確認ページの path）が無い")
    return {"argv": [node, str(道具), str(Path(file).resolve()), "--values", str(根 / "config" / "skill-values.json"),
                     "--run-prior", "--json"],
            "cwd": str(根),
            "env": {k: str(値[k]) for k in _前の答えの変数 if str(値.get(k) or "").strip()}}


def 土台の検査(file: str, 表: dict) -> dict:
    """配る前の照らし（土台の check.mjs で型と前の答え）を 1 枚に当てる → {"赤": [...], "file": 照らした path}。緑なら 赤 は空。
    窓が単独で打つ口（python3 確認ページ/確認ページ.py 土台の検査）。check.mjs が使い方の誤りで返した時（2）は止める。"""
    node = shutil.which("node")
    if not node:
        raise 道具が無い("node が無く、確認ページを土台の qa-html の検査（check.mjs）に当てられない")
    命令 = 土台の検査の命令(file, 表, 道具=str(qa_htmlの道具()), node=node)
    env = {k: v for k, v in os.environ.items() if k not in _前の答えの変数}   # 窓に残った前の会社の変数を持ち込まない
    p = subprocess.run(命令["argv"], cwd=命令["cwd"], env={**env, **命令["env"]}, capture_output=True, text=True, timeout=300)
    try:
        結果 = json.loads(p.stdout)
    except ValueError:
        結果 = None
    if p.returncode not in (0, 1) or not isinstance(結果, dict) or not isinstance(結果.get("red"), list):
        raise ValueError(f"土台の check.mjs で確認ページを照らせない（終わりの値 {p.returncode}）: {p.stderr.strip()[-300:]}")
    return {"赤": [str(x) for x in 結果["red"]], "file": 結果.get("file", 命令["argv"][2])}


def 雛形を読む() -> str:
    """qa-html の 1 つの型（土台の正本そのもの）。qa:css・qa:js・qa:foot は 1 字も変えずに使う。"""
    return _型を読む(str(qa_htmlの道具()))


既定の支給の月 = "翌月"  # 初期設定/項目.json の 支払.支給の月 の既定・芯/計算/要る値 と同じ

用たち = ("立ち上げ", "毎月")
宛先 = "artifact"   # 宛先は確認のページ（Artifact）の 1 つ＝答えは qa:submit で戻る（写す〔copy〕の置き先は畳んだ・2026-12-06）
形たち = ("choose", "mismatch", "fact", "judge")
まとまりたち = ("rule", "person", "once", "later")   # 会社の決まり → 人ごとの事実 → 今回だけの事 → 先に決めておきたい事（この順・later はいつも最後）
_道具の都合の字 = re.compile(r"文字の種類|文字コード|エンコード|番号の付け方|採番|置き場|フォルダ|ファイルの名|ファイル名|列の並び|CSV の形|CSVの形|シートの形")
_前の問いの字 = re.compile(r"前の問い|上の問い|前の答え|ほかの問いの答え|別の問いの答え")
見当のとおり = "見当のとおり"   # 前の版の行の語（問いの行の 見当 の列は畳んだ＝見込みの別枠は出ない・選択肢にあれば赤）
推奨の印 = "（推奨）"   # 前の版の行の印（読めば外す・付いていれば検査が赤＝おすすめの印は出さない）
# qa-html/2 の答えの形（型の約束）
答えの形 = "qa-html/2"
# 受付番号の形の正本（qa-html の型: R<YYMMDD>-<英数 4 字>）
受付番号の形 = re.compile(r"R\d{6}-[A-Z0-9]{4}")
分からない = "__unknown__"
分からないの語 = "分からない"   # 質問と回答の 回答 に書く語
当てはまらない = "当てはまらない"
# 形ごとに道具が後ろへ足す選択肢（ひとことに書かせる選択肢がもうあれば足さない）。fact は「当てはまらない」
足す選択肢 = {"choose": "ほかの答え", "mismatch": "ほかの答え", "judge": "別の決め方"}
その月だけの物の当てはまらない = "この月は払う物・引く物・人の変わりが 1 つも無い"
# この答えで変わる事（small.chg）の既定（設問が出す決まった語）。行の `変わる事` か選択肢の {見出し, 変わる事} が勝つ
変わる事の既定 = {
    "原本を送る": "資料を受け取るまで、この値は確定しません",
    "決まりは無い": "決まりの無い物として計算します",
    "法の線に直して払う": "法の最低線に合わせて計算し直します",
    "今の払い方のまま払う": "会社の決まりのまま計算し、法律との差は毎月お知らせします",
    "読んだとおり": "上の読んだ物のとおり計算します",
}
# なぜ聞くか（data-why）の決まった 4 文（qa-html の check.mjs の RULES.why と同じ字）と、行の 理由 の日本語
理由の文 = {
    "mismatch": "資料どうしで食い違っています",
    "missing": "資料に書いてありません",
    "law": "今の決まりが法律の決まりと合っていません",
    "once": "今回だけの事を確かめます",
}
# 給与の語への言い換えは repo の根の config/skill-values.json の docs-kit.qa-html.why（check.mjs も同じ所を読む＝文は 1 か所）
理由の文.update(json.loads((根 / "config" / "skill-values.json").read_text(encoding="utf-8"))
              .get("docs-kit", {}).get("qa-html", {}).get("why", {}))
理由の語 = {"食い違い": "mismatch", "書いてない": "missing", "法の線": "law", "今回だけ": "once"}
見つけた事の字の上限 = 60   # qa-html の check.mjs の known_line_chars と同じ
くわしくの行の上限 = 3
切り抜きの上限 = 2
分かっている事の行の上限 = 2
# 選択肢の頭の記号（A・B・①・1. など）と、記号で選択肢を指す字（qa-html の check.mjs の option_symbol・symbol_ref と同じ）
記号の頭 = re.compile(r"^\s*(?:案\s*[A-Za-zＡ-Ｚ0-9０-９]|[A-Za-zＡ-Ｚａ-ｚ](?:\s*[.．:：、)）]|\s+)|[0-9０-９]{1,2}\s*[.．:：、)）](?![0-9０-９])|[①-⑳])"
                  r"|^\s*[(（](?:[A-Za-zＡ-Ｚ]|[0-9]{1,2})[)）]")
記号で指す = re.compile(r"(?<![A-Za-z0-9])(?:案\s*)?[A-DＡ-Ｄ]\s*(?:なら|の場合|案|を選)")
# 既定で見る内部の言葉（呼ぶ側が 内部の言葉 の引数で足す）。顧客の語はここに書かない。
# Drive の物の名（質問と回答・マスタ・台帳・決まり）は 型.json の 木 から読む（写さない）
既定の内部の言葉 = ("立ち上げ", "照合", "逆算", "道具", "部品",
                 型.名("質問と回答"), 型.名("マスタ"), 型.台帳の名().split("<", 1)[0], 型.名("決まり"), ".md")
# qa-html の check.mjs の limits（evidence・where_chars・quote_chars・reading_line_chars・estimate_chars・basis_chars）と同じ数
根拠の上限 = {"数": 3, "場所": 60, "原文": 80, "読みの行": 80, "見込み": 40, "拠り所": 60}


# ── 名と置き場 ─────────────────────────────────────────────

def _支給の月を読む(支給の月) -> str | None:
    """`支払.支給の月` の字 → 当月・翌月・翌々月（段の解決 と同じそろえ方）。空・読めなければ None。"""
    if 支給の月 is None or not str(支給の月).strip():
        return None
    return 段.字をそろえる("支払.支給の月", 支給の月)


def 支給月の名と知らせ(支給月: str, 支給の月=None) -> tuple[str, list[str]]:
    """`YYYY.MM支給` か `YYYY.MM支給（M月分）` → (`YYYY.MM支給（M月分）`, 知らせ)。

    M は締めた期間の終わりの月（芯/暦.期間 と同じ式）: 会社の `支払.支給の月` が 当月 なら支給月・翌月 なら前の月・
    翌々月 なら 2 つ前の月。支給の月が渡されない・読めない時は拒まず知らせ、名に（M月分）があればそれを、無ければ
    既定の 翌月 で出す。支給の月が分かっていて（M月分）が合わない時は ValueError。"""
    m = re.fullmatch(r"(.+?支給)(?:（(\d{1,2})月分）)?", 支給月.strip())
    頭 = m.group(1) if m else ""
    if not re.fullmatch(r"\d{4}\.\d{2}支給", 頭):
        raise ValueError(f"支給月 {支給月!r} は YYYY.MM支給 の形でない")
    if not 支給月の字.その形か(頭, "殻"):
        raise ValueError(f"支給月 {支給月!r} の月が 1〜12 でない")
    書いた = int(m.group(2)) if m.group(2) else None
    中 = 支給月の字.そろえる(頭, "中")

    def 月分(語: str) -> int:
        return 暦.期間(中, "末", 語)[1].month

    語 = _支給の月を読む(支給の月)
    知らせ = []
    if 語 is not None:
        M = 月分(語)
        if 書いた is not None and 書いた != M:
            raise ValueError(f"支給月 {支給月!r} の（M月分）が 支払.支給の月＝{語} の {M} 月分でない")
    else:
        何 = "渡されていない" if 支給の月 is None or not str(支給の月).strip() else f"{str(支給の月).strip()!r} が読めない"
        合う = {月分(w): w for w in 段.支給の月の語}
        if 書いた is not None and 書いた in 合う:
            M = 書いた
            知らせ.append(f"支払.支給の月 が{何}。名の（{M}月分）はそのまま使った（{合う[M]} に当たる）")
        else:
            M = 月分(既定の支給の月)
            外れ = f"名の（{書いた}月分）は 当月〜翌々月 のどれにも当たらない。" if 書いた is not None else ""
            知らせ.append(f"支払.支給の月 が{何}。{外れ}既定の {既定の支給の月} で {M} 月分とした")
    return 支給月の字.字にする(*支給月の字.読む(頭), "置き場", 月分=M), 知らせ   # 置き場の字を組むのは正本だけ


def 支給月の名(支給月: str, 支給の月=None) -> str:
    """`支給月の名と知らせ` の名だけ（知らせは捨てる・`作る` は知らせも返す）。"""
    return 支給月の名と知らせ(支給月, 支給の月)[0]


# ── 名と置き場（会社の Drive の形・2026-11-18 オーナーと確定した設計の決定 5） ──
# 会社の確認ページの名は 型.json の 名の形.確認事項.形（`確認ページ_<会社>_<支給月>_v<版>.html`・事務所の担当者に聞くページの写し）。
# 確認ページは会社（顧客ID）ごとに 1 枚＝名の穴は会社の呼び名（出す物の名と同じ 管理表「会社」の 会社）、置き場は組のフォルダ
# （`10_会社/<組>/3_確認ページ/`）で、組に会社がいくつ在っても版は会社ごとに数える。聞く相手はいつも
# 事務所の担当者 1 人（決定 19）。置き場と前の版の行き先の正本は 初期設定/型.json の 木.確認事項の置き場 の 1 か所で、
# ここは 型の口 から読む（写さない＝型と道具が食い違えない）。読めない・形が違えば読み込みで止まる。
会社の印 = 型.組の印()   # 型.json の 置き場（`10_会社/<組>`）と同じ印＝紙と道具で名を分けない
下書きの頭 = 型.名の形("確認事項")["下書きの頭"]
名の型 = 型.名の形("確認事項")["形"]   # 名の正本（型.json 1 か所・ここで名の字を組まない）
名の頭 = 名の型.split("_", 1)[0]
# 前の形の名の頭（型.json の 名の形.確認事項.前の頭・名を付け直す前に配った物は名を変えずに読む）
前の名の頭たち = tuple(型.名の形("確認事項").get("前の頭", []))


def 置き場の表を確かめる(表) -> dict[str, tuple[str, str]]:
    """型の口.確認事項の置き場の表() → {"<組>": (置き場, 前の版の置き場), "事務所": (…)} を確かめて返す。
    行が 2 つ（`<組>` と `事務所`）でない・置き場が `/` で終わらない・`<組>` の行に `<組>` が無い時は ValueError
    （読めない表から置き場を推し量らない）。"""
    if not isinstance(表, dict):
        raise ValueError(f"確認事項の置き場の表は dict で受ける: {表!r}")
    out = {}
    for k, r in 表.items():
        r = tuple(r) if isinstance(r, (list, tuple)) else r
        if not isinstance(r, tuple) or len(r) != 2 or not all(isinstance(c, str) and c.endswith("/") for c in r):
            raise ValueError(f"確認事項の置き場の表の行が読めない（置き場と前の版の 2 つ・どちらも / で終わる）: {k}: {r!r}")
        out[k] = r
    if set(out) != {会社の印, "事務所"}:
        raise ValueError(f"確認事項の置き場の表の行は `{会社の印}` と `事務所` の 2 つ: {sorted(out)}")
    if not all(会社の印 in c for c in out[会社の印]) or any(会社の印 in c for c in out["事務所"]):
        raise ValueError(f"確認事項の置き場の表: `{会社の印}` の行だけが {会社の印} を持つ: {out}")
    return out


置き場の表 = 置き場の表を確かめる(型.確認事項の置き場の表())
# 会社の置き場と前の版の置き場のフォルダの名（給与エージェントの見張り・初期設定/始める が読む）。表から引く
置き場の名 = 置き場の表[会社の印][0].rstrip("/").rsplit("/", 1)[-1]
履歴の名 = 置き場の表[会社の印][1].rstrip("/").rsplit("/", 1)[-1]
# 確認事項を置いてよいフォルダの名を、問いの種類（`<組>`・`事務所`）ごとに（給与エージェントの見張りが読む＝名の 会社 が
# 事務所なら 事務所 の名・ほかは `<組>` の名のフォルダにだけ置ける）。表から引く
置き場の名たち = {k: v[0].rstrip("/").rsplit("/", 1)[-1] for k, v in 置き場の表.items()}
# 置き場に在ってよい名の形（配った版と下書き）。会社は字のまま・支給月は `YYYY.MM支給（M月分）`・版は 1 から。
# 末の `-<枚>` は前に 1 回の問いを枚に分けて配った頃の名（今は作らない＝1 回は 1 枚）。読んで同じ版に数える
_月の字の形 = r"\d{4}\.\d{2}支給（\d{1,2}月分）"
_名の型の穴 = {"<会社>": r"(?P<会社>[^/\\]+?)", "<支給月>": rf"(?P<月>{_月の字の形})",
             "<版>": r"(?P<版>[1-9]\d*)(?:-(?P<枚>[1-9]\d*))?"}


def _名の型から形(名の型: str) -> "re.Pattern":
    """型.json の名の形（`<会社>`・`<支給月>`・`<版>` の穴つき）→ 置き場の名の正規表現（下書きの頭も読む）。穴が揃わなければ止める。"""
    if any(名の型.count(k) != 1 for k in _名の型の穴):
        raise ValueError(f"確認事項の名の形 {名の型!r} に {'・'.join(_名の型の穴)} が 1 つずつ無い（型.json を確かめる）")
    本 = re.escape(名の型)
    for k, v in _名の型の穴.items():
        本 = 本.replace(re.escape(k), v)
    return re.compile(rf"(?P<下書き>{re.escape(下書きの頭)})?" + 本)


# 置き場に在ってよい名の形（配った版と下書き）。会社は字のまま・支給月は `YYYY.MM支給（M月分）`・版は 1 から。
# 末の `-<枚>` は前に 1 回の問いを枚に分けて配った頃の名（今は作らない＝1 回は 1 枚）。読んで同じ版に数える
名の形 = _名の型から形(名の型)
# 確認ページの名の頭（今の形と前の形・下書きも）
名の頭たち = tuple(f"{d}{h}_" for h in (名の頭, *前の名の頭たち) for d in ("", 下書きの頭))


def _表の所(組: str, 列: int) -> str:
    if not 組 or "/" in 組 or "\\" in 組:
        raise ValueError(f"組 {組!r} が置き場に使えない")
    if 組 == "事務所":
        return 置き場の表["事務所"][列]
    return 置き場の表[会社の印][列].replace(会社の印, 組)


def 置き場(組: str, 支給月: str, 支給の月=None) -> str:
    """確認事項のページを置くフォルダ（型.json の 木.確認事項の置き場: 会社は `10_会社/<組>/3_確認ページ/`・
    組が「事務所」なら表の「事務所」の行）。月のフォルダは切らない（支給月は名が持つ）。
    支給月は名と同じに確かめる（会社の `支払.支給の月` と合わなければ ValueError）。"""
    支給月の名(支給月, 支給の月)
    return _表の所(組, 0)


def _会社を確かめる(組: str, 会社) -> str:
    """確認ページの会社（名の穴・版を数える単位）を確かめて返す。会社は管理表「会社」の 会社（出す物の名と同じ呼び名）。
    無い・字でない・/ を含む・事務所の置き場と会社の置き場が食い違う（組が 事務所 なのに会社が 事務所 でない・その逆）なら ValueError
    （組の名を会社の名に代えない＝組に会社が 2 つ以上在ると名が重なる）。"""
    if not isinstance(会社, str) or not 会社.strip() or "/" in 会社 or "\\" in 会社:
        raise ValueError(f"会社 {会社!r} が確認ページの名に使えない（管理表「会社」の この会社の 会社 を渡す）")
    if (組 == "事務所") != (会社 == "事務所"):
        raise ValueError(f"組 {組!r} と会社 {会社!r}: 事務所の置き場の確認ページは 組・会社 とも「事務所」")
    return 会社


def _ほかの会社の字(組: str, 会社: str, 組の会社たち) -> frozenset:
    """組の会社たち（管理表「会社」のこの組の行の 会社＝今の呼び名の全部・止めた会社も・この会社も）→ この会社でない今の呼び名（NFC の字）。
    名の会社の字を顧客ID の会社へ結ぶ元（`_誰の名`）。事務所の置き場は「事務所」だけ。無い・字の並びでない・この会社が入っていなければ ValueError
    （組のほかの会社を知らずに名を読むと、呼び名が変わった前の版をほかの会社の名と見て黙って飛ばし、版を 1 から数え直す）。"""
    if not isinstance(組の会社たち, (list, tuple)) or not 組の会社たち or any(not isinstance(c, str) or not c.strip() for c in 組の会社たち):
        raise ValueError(f"組の会社たち は管理表「会社」の 組 {組!r} の行の 会社 の字の並びで渡す（止めた会社も・この会社も入れる・受けた物: {組の会社たち!r}）")
    字たち = {_名の字(c) for c in 組の会社たち}
    if _名の字(会社) not in 字たち:
        raise ValueError(f"組の会社たち {組の会社たち!r} に 会社 {会社!r} が無い（管理表「会社」の 組 {組!r} の行の 会社 を全部渡す）")
    if 組 == "事務所" and 字たち != {"事務所"}:
        raise ValueError(f"事務所の置き場の 組の会社たち は「事務所」だけ（受けた物: {組の会社たち!r}）")
    return frozenset(字たち - {_名の字(会社)})


def _誰の名(名の会社: str, 会社: str, ほか: frozenset) -> str:
    """名の会社の字 → 「自分」（この会社の版）／「ほか」（同じ組のほかの会社の今の呼び名＝その会社の版）／「決まらない」。
    どの会社の今の呼び名でもない字（呼び名が変わる前の名）は、組の会社が 1 つならこの会社の版（組の置き場はその組の会社の物だけ）。
    2 つ以上なら誰の版か名で決まらない＝黙って飛ばさず止める（版は会社ごとに数える＝顧客ID の会社の前の版を落とさない）。"""
    字 = _名の字(名の会社)
    if 字 == _名の字(会社):
        return "自分"
    if 字 in ほか:
        return "ほか"
    return "自分" if not ほか else "決まらない"


def _決まらない時の片付け(決まらない: list) -> str:
    return (f"誰の版か決まらない名 {決まらない!r}（組のどの会社の今の呼び名でもない＝呼び名が変わる前の名）"
            "＝その名の会社の部分を管理表「会社」の今の呼び名へ付け替える（版の番号は変えない）")


def 名(会社: str, 支給月: str, 版: int, 下書き: bool = False, 支給の月=None) -> str:
    """確認事項のページの名（型.json の 名の形.確認事項.形・`確認ページ_<会社>_<支給月の名>_v<版>.html`。1 回に配る問いは数にかかわらず 1 枚＝版は配り直しの数）。
    会社は管理表「会社」の 会社（出す物の名と同じ呼び名・事務所の置き場は「事務所」）。配る前は頭に `下書き_`。"""
    if not isinstance(版, int) or isinstance(版, bool) or 版 < 1:
        raise ValueError(f"版 {版!r} は 1 から")
    if not isinstance(会社, str) or not 会社 or "/" in 会社 or "\\" in 会社:
        raise ValueError(f"会社 {会社!r} が名に使えない")
    本 = 名の型.replace("<会社>", 会社).replace("<支給月>", 支給月の名(支給月, 支給の月)).replace("<版>", str(版))
    if not 名の形.fullmatch(本):   # 作った名が置き場の形から外れたら出さない（会社の字が形を壊す時など）
        raise ValueError(f"名 {本!r} が確認事項の名の形に合わない")
    return 下書きの頭 + 本 if 下書き else 本


# ── 確認事項の置き場（3_確認ページ/）と前の版の置き場（9_履歴/）の名の読み分け ──
# 正本はここ 1 つ。次の版（版を数える）と差し替えが同じ表を読む（写さない）。
#   今の形: `名の形`。版を数え、動かさない。
#   前の名: 名の頭が前の形（型.json の 前の頭＝確認事項_）か、支給月の字が前の字（（M月分）の無い `YYYY.MM支給`・`YYYY-MM` など 芯/支給月の字 が読む字）の名
#     ＝会社・支給月（年月）・版が読める。版に数え（番号を戻さない）、人が 9_履歴/ へ移す（止めない）。
#   読めない物: 置き場の下のフォルダ（月ごとに切った前の置き場）・ほかの名（写しの「(1)」・版の読めない名 など）
#     ＝中に前の版が在り得て版を数えられない。人が 9_履歴/ へ移す（消さない）。次の版は移すまで版を付けない。
置き場の名の類 = {
    "今の形": "版を数える・動かさない",
    "前の名": "版を数える・人が 9_履歴/ へ移す",
    "読めない物": "版を数えられない・人が 9_履歴/ へ移す",
}
前の名の形 = re.compile(rf"(?P<下書き>{re.escape(下書きの頭)})?(?:{'|'.join(map(re.escape, (名の頭, *前の名の頭たち)))})_(?P<会社>[^/\\]+?)"
                     r"_(?P<月>[^_/\\]+)_v(?P<版>[1-9]\d*)(?:-(?P<枚>[1-9]\d*))?\.html")
前の形を移す = (f"{置き場の名}/ の今の形でない物を {履歴の名}/ へ"
           f"`消す_<日>_<元の名>` で移す（消さない・版は {履歴の名}/ でも数える）")


def _片付け方(組: str) -> str:
    """今の形でない物の片付け方（次の版・作る の知らせと止める時の答え）。会社の置き場は {置き場の名}/ から、
    事務所の置き場は同じ形で置き場の {履歴の名}/ へ移す。"""
    if 組 != "事務所":
        return 前の形を移す
    return (f"{_表の所(組, 0)} の今の形でない確認事項を {_表の所(組, 1)} へ `消す_<日>_<元の名>` で移す"
            f"（消さない・版は {履歴の名}/ でも数える）")


def _月の年月(月: str) -> tuple[int, int] | None:
    """名の中の支給月の字（今の字 `YYYY.MM支給（M月分）`・前の字 `YYYY.MM支給`・`YYYY-MM` など）→ (年, 月)。読めなければ None。"""
    m = re.fullmatch(r"(.+?)(?:（\d{1,2}月分）)?", 月)
    頭 = m.group(1) if m else ""
    return 支給月の字.読む(頭) if re.fullmatch(r"\d{4}[.\-]\d{2}(?:支給)?", 頭) else None


def 置き場の名を分ける(名) -> tuple[str, dict | None]:
    """確認事項の置き場の 1 つの名 → (類, 読み)。類は `置き場の名の類` の 1 つ。読みは 今の形・前の名 の時
    {下書き, 会社, 支給月, 年月, 版, 枚}（支給月は名の字のまま・年月は (年, 月)）、読めない物 は None。フォルダは名の末の `/`。"""
    n = _名の字(名)   # Drive から NFD で渡る名も NFC で読む（会社の字が付けた名と同じ並びになる＝版を数え落とさない）
    for 類, 形 in (("今の形", 名の形), ("前の名", 前の名の形)):
        m = 形.fullmatch(n)
        年月 = _月の年月(m["月"]) if m else None
        if 年月:
            return 類, {"下書き": bool(m["下書き"]), "会社": m["会社"], "支給月": m["月"], "年月": 年月, "版": int(m["版"]),
                       "枚": int(m["枚"]) if m["枚"] else None}
    return "読めない物", None


def 名を読む(名: str) -> dict:
    """置き場の今の形の名 → {下書き, 会社, 支給月, 版, 枚}。今の形でなければ ValueError（前の名・読めない物は 9_履歴/ へ移して片付ける）。"""
    n = str(名)
    類, r = 置き場の名を分ける(n)
    if 類 != "今の形":
        raise ValueError(f"{n!r} は {置き場の名}/ の今の名の形 `{名の頭}_<会社>_<YYYY.MM支給（M月分）>_v<版>.html` でない"
                         f"（{類}: {置き場の名の類[類]}）。{前の形を移す}・事務所の置き場は {_片付け方('事務所')}")
    return {k: r[k] for k in ("下書き", "会社", "支給月", "版", "枚")}


def _名の並びか(何: str, 並び) -> list:
    """前の版の名の並び（省く・None は空の並び）。1 つの字・dict・字でない中身は形の誤りとして止める。"""
    if 並び is None:
        return []
    if not isinstance(並び, (list, tuple)):
        raise ValueError(f"{何} を名の並びで渡す（受けた物: {並び!r}）")
    if any(not isinstance(n, str) for n in 並び):
        raise ValueError(f"{何} の中身は名の字だけで渡す（Drive の一覧の dict などは名の字へ直す・受けた物: {並び!r}）")
    return list(並び)


# 9_履歴/ へ移した物（確認事項の前の版・配りの写し）の名 `消す_<消す日>_<元の名>` の形の正本はここ 1 か所。
# 組む側（差し替え・配る手順）も読む側（次の版）もここから引く。
消す名の頭 = "消す_"
消す名の日 = r"\d{4}-\d{2}-\d{2}"
消す名の形 = re.compile(re.escape(消す名の頭) + r"(?P<日>" + 消す名の日 + r")_(?P<元>[^/]+/?)")


def 消す名(消す日, 元の名: str) -> str:
    """`消す_<消す日 YYYY-MM-DD>_<元の名>`（元の名は / を含まない 1 つの名。フォルダは末の / ごと）。形に合わなければ拒む。"""
    名 = f"{消す名の頭}{消す日}_{元の名}"
    m = 消す名の形.fullmatch(名)
    if not m:
        raise ValueError(f"消す名 {名!r} が {消す名の頭}<YYYY-MM-DD>_<元の名> の形でない")
    try:
        _dt.date.fromisoformat(m.group("日"))
    except ValueError as e:
        raise ValueError(f"消す名 {名!r} の消す日が暦に無い日") from e
    return 名


def 消す名を読む(名: str) -> tuple[str, str] | None:
    """`消す_<日>_<元の名>` を (日, 元の名) に読む（形でなければ None）。"""
    m = 消す名の形.fullmatch(名) if isinstance(名, str) else None
    return (m.group("日"), m.group("元")) if m else None


def 履歴の名を分ける(名) -> tuple[str, dict | None]:
    """前の版の置き場（9_履歴/）の 1 つの名 → (類, 読み)。差し替えが付ける `消す_<日>_` を外して `置き場の名を分ける` で読む
    （置き場と同じ表＝今の形も前の名も同じに数える）。9_履歴/ はほかの物の前の版も並ぶ所＝読めない物は確認事項でない物。"""
    消す = 消す名を読む(_名の字(名))
    return 置き場の名を分ける(消す[1] if 消す else 名)


def 次の版(組: str, 支給月: str, 今ある名=None, 履歴にある名=None, 支給の月=None, *, 会社: str, 組の会社たち) -> dict:
    """置き場（`置き場` の返すフォルダ・組のフォルダ）に今ある名と、前の版の置き場（`9_履歴/`）にある名の一覧から、会社 の次に配る版と、差し替える前の版を返す。
    会社は管理表「会社」の 会社（名の穴・版は会社ごとに数える＝同じ組の置き場に並ぶほかの会社の名は数えない）。
    組の会社たちは管理表「会社」のこの組の行の 会社 の全部（`_ほかの会社の字`）。名の会社の字は `_誰の名` で会社へ結ぶ: 呼び名が変わる前の名も
    組の会社が 1 つならこの会社の版に数え、2 つ以上で誰の版か決まらなければ止める（黙って飛ばすと版を 1 から数え直す）。
    新しい版は同じ会社・支給月（年月で比べる）の前の版（どちらの置き場の名も・今の形も前の名も）の最大の次。省いた並びは空とみる（読むのは窓が Drive の一覧から）。前に分けて配った枚（`_v<版>-<枚>.html`・今は作らない）も同じ版に数える。
    下書きは数えない。ほかの支給月の名は数えない（同じ置き場に月が並ぶ）。名の読み分けは `置き場の名を分ける` の 1 つの表。

    同じ会社の前の名（`確認事項_…`＝前の頭・前の支給月の字の名）は版に数えて止めない（移す前の名 に返す・人が 9_履歴/ へ移す）。
    止める物（ValueError を 1 つ・在る物を全部並べる）: 読めない物（フォルダ・形の外の名＝中や名に前の版が在り得る）は答えを
    1 つ「前の形を移す」にまとめる。黙って飛ばすと版を 1 から数え直す。読めた名のほかの会社の名（同じ組のほかの会社の版）は数えず止めない。
    事務所の置き場の会社の名と、会社の置き場の事務所の名は置き違い（名で置き場が決まる）として止める。
    事務所の置き場（`00_事務所/`）は事務所のルール.md・管理表 などと同じフォルダ＝確認ページの頭（`確認ページ_`・前の頭 `確認事項_`・下書きも）の
    無い名だけは確認事項でないと見て数えない。
    9_履歴/ の名は `履歴の名を分ける` で読み、同じ会社・支給月の配った版だけ数える（読めない物は確認事項でない物＝飛ばす）。
    返す物: 版・名・下書きの名・置き場・前の版（無ければ None・前の版を前に分けて配っていれば 1 枚目）・前の版たち（今の置き場の今の形の
    前の版の全部の名＝前に分けて配った版は全部の枚）・移す前の名（今の置き場の前の名の並び）。前の版たちは 差し替え の手順で 1 つずつ 9_履歴/ へ移す。"""
    今ある名 = _名の並びか("今ある名（置き場の名）", 今ある名)
    履歴にある名 = _名の並びか("履歴にある名（9_履歴/ の名）", 履歴にある名)
    月 = 支給月の名(支給月, 支給の月)
    年月 = _月の年月(月)
    会社 = _会社を確かめる(組, 会社)
    ほか = _ほかの会社の字(組, 会社, 組の会社たち)
    読んだ, 前の名たち, 読めない, 置き違い, 決まらない = [], [], [], [], []
    字の会社 = _名の字(会社)   # 照らすのは NFC の字・返す名（前の版たち・移す前の名）は Drive が渡した字のまま（その名で移す）
    for n in map(str, 今ある名):
        字 = _名の字(n)
        if 組 == "事務所" and not 字.startswith(名の頭たち):   # 会社の 3_確認ページ は確認事項だけの置き場（型の物を置かない＝Drive の型 §2）
            continue   # 00_事務所 に並ぶ確認事項でない物（事務所のルール.md・管理表・質問と回答・9_履歴/）
        類, r = 置き場の名を分ける(n)
        if 類 == "読めない物":
            読めない.append(n)
            continue
        if (_名の字(r["会社"]) == "事務所") != (字の会社 == "事務所"):   # 事務所の置き場の会社のページ・会社の置き場の事務所のページ
            置き違い.append(n)
            continue
        誰 = _誰の名(r["会社"], 会社, ほか)
        if 誰 == "ほか":   # 同じ組の置き場に並ぶほかの会社の確認ページ＝その会社の版（数えない）
            continue
        if 誰 == "決まらない":
            決まらない.append(n)
            continue
        if 類 == "前の名":
            前の名たち.append(n)
        if r["年月"] == 年月 and not r["下書き"]:
            読んだ.append((r["版"], r["枚"] or 0, n, 類))
    古い = []
    for n in map(str, 履歴にある名):
        類, r = 履歴の名を分ける(n)
        if not r or r["年月"] != 年月 or r["下書き"]:   # 読めない物は確認事項でない物（9_履歴/ はほかの物の前の版も並ぶ）
            continue
        誰 = _誰の名(r["会社"], 会社, ほか)
        if 誰 == "決まらない":
            決まらない.append(n)
        elif 誰 == "自分":
            古い.append(r["版"])
    if 読めない or 置き違い or 決まらない:
        raise ValueError("版を数えられない: " + "／".join(
            ([f"読めない物 {読めない!r}（{置き場の名の類['読めない物']}）＝{_片付け方(組)}"] if 読めない else [])
            + ([f"置き違い {置き違い!r}＝事務所の置き場と会社の置き場の取り違え（その名の置き場へ移す）"] if 置き違い else [])
            + ([_決まらない時の片付け(決まらない)] if 決まらない else [])))
    読んだ.sort()
    今の = [x for x in 読んだ if x[3] == "今の形"]
    前 = 今の[-1][0] if 今の else None
    前たち = [n for v, _, n, _ in 今の if v == 前]
    版 = max([v for v, _, _, _ in 読んだ] + 古い, default=0) + 1
    return {
        "版": 版,
        "名": 名(会社, 支給月, 版, 支給の月=支給の月),
        "下書きの名": 名(会社, 支給月, 版, 下書き=True, 支給の月=支給の月),
        "置き場": 置き場(組, 支給月, 支給の月),
        "前の版": 前たち[0] if 前たち else None,
        "前の版たち": 前たち,
        "移す前の名": 前の名たち,
    }


def 差し替え(組: str, 支給月: str, 前の名: str, 消す日: str, 支給の月=None, *, 会社: str, 組の会社たち) -> dict:
    """配り直した時に前の版を型の文書の表の「前の版」（`10_会社/<組>/9_履歴/`・事務所は `00_事務所/9_履歴/`）へ `消す_<日>_` を付けて移す手順（窓が当てる）。
    前の名は同じ会社の確認事項の名でなければ ValueError（古い形の名・ほかの会社の名を移す手順を出さない）。
    同じ会社かは 次の版 と同じ `_誰の名` で決める（呼び名が変わる前の名の前の版も移す）。"""
    if not re.fullmatch(消す名の日, 消す日):
        raise ValueError(f"消す日 {消す日!r} は YYYY-MM-DD でない")
    会社 = _会社を確かめる(組, 会社)
    r = 名を読む(前の名)
    if _誰の名(r["会社"], 会社, _ほかの会社の字(組, 会社, 組の会社たち)) != "自分" or r["下書き"]:
        raise ValueError(f"{前の名!r} は会社「{会社}」の配った版の名でない")
    return {"する": "移す", "元": 置き場(組, 支給月, 支給の月) + 前の名, "先": _表の所(組, 1) + 消す名(消す日, 前の名)}


def 前の版の消す日(今日: str) -> str:
    """配り直して 9_履歴/ へ移す前の版・下書きの消す日（置いた日の翌月末）。窓が日を選ばない＝ここ 1 か所。今日は YYYY-MM-DD。"""
    import datetime as _dt
    import calendar as _cal
    try:
        d = _dt.date.fromisoformat(str(今日))
    except ValueError:
        raise ValueError(f"今日 {今日!r} は YYYY-MM-DD でない") from None
    y, m = d.year + d.month // 12, d.month % 12 + 1
    return _dt.date(y, m, _cal.monthrange(y, m)[1]).isoformat()


_版の項目の形 = re.compile(r'<input type="hidden" name="__版__" value="(?P<字>[^"]*)">')


def 配る手順(組: str, 支給月: str, 置く物, 今ある名, 履歴にある名, 今日: str, 下書き: bool = False,
          支給の月=None, *, 会社: str, 組の会社たち) -> dict:
    """配る窓（確認ページを Drive に置く口）が当てる手順（`Drive の型.md` §2「窓が Drive に置く物」の確認事項の行）。
    1 回に置くのは 1 つの版の 1 枚（`作る` の返した `(名, html)`・下書きなら `(下書きの名, html)`）。
    名を窓が組まない: 置く名が 次の版 が今の置き場（`今ある名`）と前の版の置き場（`履歴にある名`）から決めた版の名
    （`_v<版>.html`・下書きなら `下書き_` つき）と 1 字も違えば ValueError（前と同じ版・飛んだ版・下書き_ のまま配る を通さない）。
    中身も照らす: html の `__版__` の値が 版の字 と違えば ValueError（名だけ付け替えた file・別の版の html を通さない）。

    返す物:
      名・置き場・版＝新しく置く file の名と置き場（同じ名の file が在っても上書きしない＝前の版の file の中身を差し替えない）
      上書き＝下書きを置き直す時だけ True（今の置き場に在る同じ名の下書きの中身を差し替える）。ほかは False
      移す＝置いた後に 1 回当てる移しの手順（`{する: 移す, 元, 先}`）: 配る時は前の版たち（前に分けて配った版は全部の枚）と、
        同じ会社・支給月の残った下書きの全部を前の版の置き場へ `消す_<前の版の消す日>_<名>` で移す。下書きを置く時は、
        今置く下書きと違う名の古い下書き（ほかの版・前に分けて作った枚）だけを移す。移した file はリンク共有を外す（窓）。"""
    if (not isinstance(置く物, (list, tuple)) or len(置く物) != 2 or not all(isinstance(y, str) for y in 置く物)):
        raise ValueError("置く物は 1 つの版の 1 枚の (名, html) で渡す（作る の返した 名〔下書きなら 下書きの名〕と html）"
                         f"（受けた物の形: {type(置く物).__name__}）")
    今ある名 = _名の並びか("今ある名（置き場の名）", 今ある名)
    v = 次の版(組, 支給月, 今ある名, 履歴にある名, 支給の月, 会社=会社, 組の会社たち=組の会社たち)
    want = 名(会社, 支給月, v["版"], 下書き=下書き, 支給の月=支給の月)
    n, h = 置く物
    if n != want:
        raise ValueError(f"置く名 {n!r} が置き場の今の名から決めた{'下書きの' if 下書き else ''}名 {want!r} と違う"
                         "＝確認ページを `作る` で今の置き場の名から作り直し、返った名で置く（名を手で組まない）")
    m = _版の項目の形.findall(h)
    字 = 版の字(支給月, v["版"], 支給の月)
    if m != [字]:
        raise ValueError(f"{n!r} の中身の版 {m!r} が名の版の字 {字!r} と違う＝名だけ付け替えた file を置かない（作る で作り直す）")
    消す日 = 前の版の消す日(今日)
    移す = [] if 下書き else [差し替え(組, 支給月, x, 消す日, 支給の月, 会社=会社, 組の会社たち=組の会社たち) for x in v["前の版たち"]]
    移す += _下書きを移す(組, 支給月, 今ある名, 消す日, 支給の月, 残す=(want,) if 下書き else (), 会社=会社, 組の会社たち=組の会社たち)
    return {"名": want, "置き場": v["置き場"], "版": v["版"], "下書き": bool(下書き),
            "上書き": bool(下書き) and want in set(map(str, 今ある名)), "移す": 移す}


def _下書きを移す(組: str, 支給月: str, 今ある名, 消す日: str, 支給の月=None, 残す=(), *, 会社: str, 組の会社たち) -> list[dict]:
    """同じ会社・支給月の下書き（`下書き_` の今の形の名）を前の版の置き場へ `消す_<消す日>_<名>` で移す手順（残す名は除く）。
    配る手順 と 残った下書きを移す の 1 か所。同じ会社かは 次の版 と同じ `_誰の名`（誰の下書きか決まらなければ止める）。"""
    元の所, 先の所 = 置き場(組, 支給月, 支給の月), _表の所(組, 1)
    月 = 支給月の名(支給月, 支給の月)
    会社 = _会社を確かめる(組, 会社)
    ほか = _ほかの会社の字(組, 会社, 組の会社たち)
    out, 決まらない = [], []
    for n in map(str, 今ある名):
        m = 名の形.fullmatch(_名の字(n))
        if not (m and m["下書き"] and m["月"] == 月 and n not in 残す):
            continue
        誰 = _誰の名(m["会社"], 会社, ほか)
        if 誰 == "決まらない":
            決まらない.append(n)
        elif 誰 == "自分":
            out.append({"する": "移す", "元": 元の所 + n, "先": 先の所 + 消す名(消す日, n)})
    if 決まらない:
        raise ValueError("下書きを移せない: " + _決まらない時の片付け(決まらない))
    return out


def 残った下書きを移す(組: str, 支給月: str, 今ある名, 今日: str, 支給の月=None, *, 会社: str, 組の会社たち) -> dict:
    """配らずに終わった月（答えが全部そろった・問いが無くなった）に置き場へ残った同じ会社・支給月の下書きを、前の版の置き場
    （`9_履歴/`）へ `消す_<前の版の消す日＝今日の翌月末>_<名>` で移す手順だけを返す（移すだけ・消さない・何も置かない）。
    配る時の下書きの移しは 配る手順 の `移す` が持つ（同じ `_下書きを移す`）。残った下書きが無ければ `移す` は []。
    起きた形: 配らずに終わった月の `下書き_確認事項_…` が置き場に残り、次の月の確認と見分けられなかった。"""
    今ある名 = _名の並びか("今ある名（置き場の名）", 今ある名)
    return {"移す": _下書きを移す(組, 支給月, 今ある名, 前の版の消す日(今日), 支給の月, 会社=会社, 組の会社たち=組の会社たち)}


# ── 問いの JSON を読む ─────────────────────────────────────────

def _鍵(番号: str) -> str:
    """問いの鍵 → ページの鍵（data-qkey・答えの name。半角英数字と _）。"""
    return re.sub(r"[^A-Za-z0-9_]", "_", 番号)


def _選択肢の字(行: dict) -> list[str]:
    if isinstance(行.get("選択肢"), list):
        return [str(x.get("見出し", "") if isinstance(x, dict) else x).strip() for x in 行["選択肢"]
                if str(x.get("見出し", "") if isinstance(x, dict) else x).strip()]
    return [x.strip() for x in re.split(r"[／|｜]", str(行.get("答え方の例", ""))) if x.strip()]


def _字の並び(v, 区切り=r"[／\n]") -> list[str]:
    """list か、区切りの字で並べた文字列 → 空でない字の list。"""
    if isinstance(v, (list, tuple)):
        return [str(x).strip() for x in v if str(x).strip()]
    return [x.strip() for x in re.split(区切り, str(v or "")) if x.strip()]


def _分かっている事(行: dict) -> list[str]:
    """見つけた事（`.known`）の行。`分かっている事`（資料名・場所・値）か、無ければ探した資料から起こす。"""
    v = 行.get("分かっている事")
    行たち = _字の並び(v, r"\n") if v else []
    if 行たち:
        return 行たち
    探した = _字の並び(行.get("探した資料"), r"[、,\n]")
    if 探した:
        行たち.append(f"{'、'.join(探した)} に書いてありません。")
    return 行たち   # 見込みは書かない（問いの行に 見当 の列は無い）


def _資料の名たち(行: dict) -> list[str]:
    """見つけた事が指す読んだ資料の名（`資料` と `探した資料`）。"""
    return list(dict.fromkeys([*_字の並び(行.get("資料"), r"[、,\n]"), *_字の並び(行.get("探した資料"), r"[、,\n]")]))


def _理由(行: dict) -> str:
    """なぜ聞くか（data-why）。行の `理由`（mismatch・missing・law・once か 食い違い・書いてない・法の線・今回だけ）。
    締め（LLM）が書く物で、無ければ空（既定で埋めない＝問いの検査が赤）。"""
    v = str(行.get("理由") or "").strip()
    return 理由の語.get(v, v)


def _くわしく(行: dict) -> list[str]:
    return _字の並び(行.get("くわしく"), r"\n")




def 読点で分ける(字) -> list[str]:
    """「、」で並べた字を分ける（「…」の中の 、 では分けない）。初期設定/設問.py の 読点で分ける と同じ。"""
    out, 今, 深さ = [], "", 0
    for c in str(字 or ""):
        深さ += (c == "「") - (c == "」")
        if c == "、" and 深さ <= 0:
            out.append(今)
            今 = ""
        else:
            今 += c
    out.append(今)
    return [x.strip() for x in out if x.strip()]


def _根拠(行: dict) -> list[dict]:
    """根拠（`場所`＝「資料の名：場所「原文」」を、で並べた字）→ [{資料, 場所, 原文}]。資料か場所の欠けた物は数えない。"""
    out = []
    for x in 読点で分ける(行.get("場所")):
        資料, _, 残り = x.partition("：")
        m = re.fullmatch(r"(.*?)「(.*)」", 残り.strip())
        場所, 原文 = ((m.group(1), m.group(2)) if m else (残り, ""))
        if 資料.strip() and 場所.strip():
            out.append({"資料": 資料.strip(), "場所": 場所.strip(), "原文": 原文.strip()})
    return out


def _リンクの表(行: dict) -> dict:
    """`資料のリンク`（資料の Drive の URL を、で並べる・資料・探した資料 と同じ順・無い物は「（リンク無し: 訳）」）→
    {資料の名: {url, no_url}}。名とリンクは位置で組むので、数が違えば 1 つも組まない（ずれた組で別の資料のリンクを付けない＝
    どの資料もリンクが無い赤で止まる）。"""
    out = {}
    名たち, 字たち = _資料の名たち(行), 読点で分ける(行.get("資料のリンク"))
    if len(名たち) != len(字たち):
        return out
    for 名, v in zip(名たち, 字たち):
        m = re.fullmatch(r"（リンク無し(?:[:：]\s*(.*))?）", v.strip())
        out[名] = {"url": "", "no_url": (m.group(1) or "").strip() or "訳なし"} if m else {"url": v.strip(), "no_url": ""}
    return out


def _行の資料の元(行: dict) -> dict:
    """行の資料 → {名: {名, url, no_url, 置き場, 親}}。url・no_url の正本は行の `資料のリンク` の字（問いの行の列）。置き場・親 は
    行の `資料の元`（設問.まとめる が 質問と回答.資料の元 で組んだ物）の同じ名・同じ url の物からだけ取る（前の版で聞いた行は
    資料の元 が無い＝置き場・親 は空のまま＝リンクの検査が赤で止める）。"""
    元 = {x["名"]: x for x in map(qa.資料の元, 行.get("資料の元") or []) if x["名"]}
    out = {}
    for 名, v in _リンクの表(行).items():
        x = 元.get(名) or {}
        場 = {k: x[k] for k in ("置き場", "親")} if v["url"] and x.get("url") == v["url"] else {}
        out[名] = {**qa.資料の元(名), **v, **場}
    return out


def _形(行: dict) -> str:
    """行の形。締め（LLM）が書く物で、無ければ空（既定で埋めない＝問いの検査が赤）。"""
    return str(行.get("形") or "").strip()


def _値の鍵(語: str) -> str:
    """選択肢の字 → 選択肢の鍵（value）。字から決まる（版が変わっても同じ字なら同じ鍵）。"""
    return "c" + hashlib.sha1(語.encode("utf-8")).hexdigest()[:8]


def _変わる事の表(行: dict) -> dict:
    v = 行.get("変わる事")
    if isinstance(v, dict):
        return {str(k).strip(): str(x).strip() for k, x in v.items()}
    out = {}
    for x in _字の並び(v):   # 「語＝変わる事／語＝変わる事」
        if "＝" in x:
            k, _, w = x.partition("＝")
            out[k.strip()] = w.strip()
    return out


def _選択肢(行: dict) -> list[dict]:
    """行の選択肢 → [{鍵, 語, 見出し, 変わる事, 添え書き, 推奨}]。語＝質問と回答の 回答 に書く字。
    変わる事（small.chg）は行の `変わる事`（{語: 文}・「語＝文／…」）か選択肢の {見出し, 変わる事} か、語ごとの既定。
    最後に形ごとの「ほかの答え」「別の決め方」か「当てはまらない」を足す（「分からない」は HTML の側で全問の最後に置く）。"""
    形 = _形(行)
    表 = _変わる事の表(行)
    out = []
    元 = 行.get("選択肢") if isinstance(行.get("選択肢"), list) else _選択肢の字(行)
    if 形 == "fact" and not 元:
        元 = ["分かる（補足に書く）"]
    for o in 元:
        if isinstance(o, dict):
            語 = str(o.get("見出し", "")).strip()
            推奨, 見出し, 変わる = bool(o.get("推奨")), 語, str(o.get("変わる事", "")).strip()   # 推奨は検査が赤にするだけ（出さない）
            if m := re.fullmatch(r"(.+?)（(補足に[^）]*)）", 語):
                見出し = m.group(1)   # 見出しには書かない＝印（data-supp）で欄の名が「この答えでは書いてください」に変わる
                # 字だけの選択肢と同じ既定（振り分けを持たせて {見出し} にしただけで変わる事が消えない＝1 か所の読み）
                変わる = 変わる or ("訳を" if "訳" in m.group(2) else "") + "ひとことに書いた事で計算します"
        else:
            語 = str(o).strip()
            推奨 = 語.endswith(推奨の印)
            if 推奨:
                語 = 語[: -len(推奨の印)].strip()
            見出し, 変わる = 語, ""
            if m := re.fullmatch(r"(.+?)（(補足に[^）]*)）", 語):
                見出し = m.group(1)
                変わる = ("訳を" if "訳" in m.group(2) else "") + "ひとことに書いた事で計算します"
        if not 語 or (形 == "fact" and 語 == 当てはまらない):
            continue   # fact の「当てはまらない」は形の最後に 1 つだけ足す
        変わる = 表.get(語) or 変わる or 変わる事の既定.get(見出し, "")
        out.append({"鍵": _値の鍵(語), "語": 語, "見出し": 見出し,
                    "変わる事": 変わる, "添え書き": "", "推奨": 推奨})
    for o in out:
        o["要る"] = bool(_補足を頼む語.search(o["語"])) or _ひとことを頼む(o)
    ひとこと型 = any("ひとこと" in o["変わる事"] for o in out) or any(o["見出し"] in 足す選択肢.values() for o in out)
    if 形 == "fact":
        out.append({"鍵": "none", "語": 当てはまらない, "見出し": 当てはまらない, "変わる事": "",
                    "添え書き": その月だけの物の当てはまらない if qa.その月だけの物か(行) else "", "推奨": False})
    elif not ひとこと型 and 形 in 足す選択肢:   # 形の無い行は足さない（問いの検査が赤にする）
        語 = 足す選択肢[形]
        out.append({"鍵": "other", "語": 語, "見出し": 語, "変わる事": "", "添え書き": "", "推奨": False})   # ページの字は LLM が書く（ここは鍵と 要る だけ）
    for o in out:
        o["要る"] = o.get("要る") or o["鍵"] == "other" or o["見出し"] in 足す選択肢.values() or _ひとことを頼む(o)
    return out


# ひとことに書かせる選択肢の字（qa-html の check.mjs の RULES.supp_ask と同じ）。当たる選択肢には data-supp="need" を付ける。
_ひとことの字 = re.compile(r"ひとこと|補足に書|補足欄|下の欄")
_補足を頼む語 = re.compile(r"（補足に[^）]*）$")   # 補足に書く事を頼む選択肢の語の尾


def _ひとことを頼む(o: dict) -> bool:
    """選択肢がひとことに書く事を頼むか（見出し・添え書き・変わる事の字）。"""
    return bool(_ひとことの字.search(" ".join((o["見出し"], o["添え書き"], o["変わる事"]))))


# ── 問いの検査 ─────────────────────────────────────────────

def _問いの記録だけの列(行: dict) -> list[str]:
    """1_問い（問いの記録）にだけ在って問いの行に無い列のうち、行が持つ物（質問 を持つ行は問いの行として読む＝空の並び）。"""
    if str(行.get("質問", "")).strip():
        return []
    問いの行の列 = set(qa.問いの行の列名())
    return [c for c in 型.見出し("質問と回答", "問い") if c not in 問いの行の列 and c in 行]


def 問いの検査(行たち: list[dict], 内部の言葉: list[str] | tuple = (), 人の名: dict | None = None) -> list[str]:
    """qa-html の決まりのうち機械で見られる物。決まり外れを赤の 1 行ずつで返す（空なら緑）。

    1 問 1 行・形が 4 つのどれか・選択肢 2 つ以上・おすすめの印を付けない・選択肢に記号を付けない・
    記号で選択肢を指さない・内部の言葉を含まない・問いの鍵が在って重ならない。
    前提（qa-html の前提の 3 段）: 何について（`対象` 1〜3 つ）・なぜ聞くか（`理由` が 4 つのどれか）・見つけた事（2 行まで）と
    それが指す読んだ資料（`資料` か `探した資料`）・くわしく（3 行まで）・選択肢ごとの変わる事・切り抜き（2 枚まで・写る人は
    問いの人だけ）・根拠（場所・実物＝原文か切り抜き・AI の読み）・前の問いに寄りかからない・道具の都合を聞かない。前提が書けない問いは出さない。
    問いの字数・1 問に 2 つ・数を書かせる形・内部の言葉は、作る段と同じ土台の検査（check.mjs）に問いごとに当てる（`問いの型の検査`）
    ＝組んだ所で赤になり、html を作る段で初めて赤になる事は無い。
    人の名（{NO: 氏名}）を渡した時（作る段）は、問いの人（about・who）を氏名で出し、名の無い NO を問いごとに赤にする（ページに社員番号を出さない）。"""
    赤 = []
    if not 行たち:
        return ["問いが 1 つも無い"]
    語たち = [w for w in (*既定の内部の言葉, *内部の言葉) if w]
    鍵たち: dict[str, str] = {}
    for i, 行 in enumerate(行たち, 1):
        番号 = str(行.get("問いの鍵", "")).strip()
        id = f"問い {i}（{番号 or '鍵なし'}）"
        if not 番号:
            赤.append(f"{id}: 問いの鍵が無い")
        elif _鍵(番号) in 鍵たち:
            赤.append(f"{id}: 問いの鍵が {鍵たち[_鍵(番号)]} と重なる")
        else:
            鍵たち[_鍵(番号)] = 番号
        記録の列 = _問いの記録だけの列(行)
        if 記録の列:   # 1_問い の行（問いの記録）を渡した＝前提の列が無いので、欠けた列ごとの赤を並べず 1 つの赤で直し方を言う
            赤.append(f"{id}: 1_問い の行（問いの記録・{'・'.join(記録の列)} を持ち 質問 が無い）を渡した。1_問い の行は前提を列 前提 に字で持ち、問いの行の形でない。"
                      "確認ページへ渡す問いの行は 質問と回答.問いの行 で組む（前提の列 対象・理由・資料・くわしく などを持つ 問いの行 の形）")
            continue
        try:
            qa.前提の字(行)   # 1_問い の列 前提（前提の正本）に入らない大きさの問いは出さない（上限は緩めない）
        except ValueError as e:
            赤.append(f"{id}: {e}")
        赤 += [f"{id}: {t}" for t in 振り分けの崩れ(行)]   # 崩れた振り分けは候補の行に書けない（`選択肢の振り分け`）＝作る の前に止める
        問い = str(行.get("質問", "")).strip()
        if not 問い:
            赤.append(f"{id}: 質問が空")
        elif "\n" in 問い or "\r" in 問い:
            赤.append(f"{id}: 質問が 2 行以上（1 問 1 行にする・見つけた事は別に渡す）")
        形 = _形(行)
        if 形 not in 形たち:
            赤.append(f"{id}: 形 {形!r} は {'・'.join(形たち)} のどれでもない")
            continue
        # 前提の 4 欄（書けない問いは出さない）
        札 = _字の並び(行.get("対象"))
        if not 札:
            赤.append(f"{id}: 何について（対象＝誰／いつ／何の札）が無い（前提が書けない問いは出さない）")
        理由 = _理由(行)
        if 理由 not in 理由の文:
            赤.append(f"{id}: なぜ聞くか（理由）{理由!r} は {'・'.join(理由の文)} のどれでもない")
        elif 形 == "mismatch" and 理由 != "mismatch":
            赤.append(f"{id}: 食い違いの問い（mismatch）のなぜ聞くかは mismatch")
        if 形 == "mismatch" and len(行.get("切り抜き") or []) not in (0, 2):
            赤.append(f"{id}: 食い違いの問いの切り抜きは 0 枚か 2 枚（2 つの資料を横に並べる）")
        分かる = _分かっている事(行)
        if not 分かる:
            赤.append(f"{id}: 見つけた事（資料名・場所・値）が無い（前提が書けない問いは出さない）")
        elif len(分かる) > 分かっている事の行の上限:
            赤.append(f"{id}: 見つけた事が {len(分かる)} 行（{分かっている事の行の上限} 行まで・残りは くわしく へ）")
        for x in 分かる:
            if len(re.sub(r"\s", "", x)) > 見つけた事の字の上限:
                赤.append(f"{id}: 見つけた事の 1 行が {len(re.sub(r'\s', '', x))} 字（{見つけた事の字の上限} 字まで・残りは くわしく へ）")
        if not _資料の名たち(行):
            赤.append(f"{id}: 見つけた事が読んだ資料を指していない（資料 か 探した資料 に資料の名）")
        くわ = _くわしく(行)
        if not くわ:
            赤.append(f"{id}: くわしく が無い（前提が書けない問いは出さない）")
        elif len(くわ) > くわしくの行の上限:
            赤.append(f"{id}: くわしく が {len(くわ)} 行（{くわしくの行の上限} 行まで）")
        切 = 行.get("切り抜き") or []
        if len(切) > 切り抜きの上限:
            赤.append(f"{id}: 切り抜きが {len(切)} 枚（{切り抜きの上限} 枚まで）")
        for c in 切:
            if str(c.get("資料", "")).strip() not in _資料の名たち(行):
                赤.append(f"{id}: 切り抜きの資料「{c.get('資料', '')}」が 資料・探した資料 に無い（読んだ資料の一覧に載らない）")
            if not re.fullmatch(r"data:image/(?:png|jpeg|gif|webp);base64,[A-Za-z0-9+/=]+", str(c.get("画像", ""))):
                赤.append(f"{id}: 切り抜きの画像は data:image/…;base64 だけ（ページに埋め込む）")
            if not str(c.get("写っている事", "")).strip():
                赤.append(f"{id}: 切り抜きに写っている事が無い")
            for n in _字の並び(c.get("写っている人"), r"[、,\n]"):
                if n not in _写せる人(行):
                    赤.append(f"{id}: 切り抜きに問いの人の外の人「{n}」が写っている（写せるのは問いの人が 1 人の問いのその人の NO だけ・ほかの人の行は塗る）")
        字 = _選択肢の字(行)
        if 形 != "fact" and len(字) < 2:
            赤.append(f"{id}: 選択肢が {len(字)} つ（2 つ以上）")
        if 形 in ("choose", "mismatch") and len(字) >= 3 and "どちら" in 問い:
            赤.append(f"{id}: 選択肢が {len(字)} つなのに「どちら」と聞いている（3 つ以上は「どれ」）")
        選 = _選択肢(行)
        if any(o["推奨"] for o in 選):
            赤.append(f"{id}: 選択肢におすすめの印がある（見込みを前提にさせない）")
        if any(o["語"] == 見当のとおり for o in 選):
            赤.append(f"{id}: 選択肢に「{見当のとおり}」がある（問いの行に 見当 の列は無い＝見込みの別枠は出ない・選択肢から外す）")
        # 根拠（2026-11-17 オーナー: どのファイルのどこをどう読んだから聞くかを、リンクと実物で見せる）
        根拠 = _根拠(行)
        if not 根拠:
            赤.append(f"{id}: 根拠の場所が無い（場所＝「資料の名：PDF はページと欄・シートはタブとセルの範囲」）")
        elif not (any(e["原文"] for e in 根拠) or 切):
            赤.append(f"{id}: 根拠の実物が無い（場所の原文の引用か切り抜きが 1 つ以上）")
        if len(根拠) > 根拠の上限["数"]:
            赤.append(f"{id}: 根拠が {len(根拠)} つ（{根拠の上限['数']} つまで）")
        for e in 根拠:
            if e["資料"] not in _資料の名たち(行):
                赤.append(f"{id}: 根拠の資料「{e['資料']}」が 資料・探した資料 に無い（読んだ資料の一覧に載らない）")
            if len(e["場所"]) > 根拠の上限["場所"]:
                赤.append(f"{id}: 根拠の場所が {len(e['場所'])} 字（{根拠の上限['場所']} 字まで）: {e['場所'][:20]}")
            if len(e["原文"]) > 根拠の上限["原文"]:
                赤.append(f"{id}: 根拠の原文の引用が {len(e['原文'])} 字（{根拠の上限['原文']} 字まで・長い原文は 原文 の列へ）")
        読み = _字の並び(行.get("AIの読み"), r"\n")
        if not 読み:
            赤.append(f"{id}: AI の読みが無い（こう読んだ→ここが決まらない を 1〜3 行）")
        elif len(読み) > 3:
            赤.append(f"{id}: AI の読みが {len(読み)} 行（3 行まで）")
        for l in 読み:
            if len(l) > 根拠の上限["読みの行"]:
                赤.append(f"{id}: AI の読みの 1 行が {len(l)} 字（{根拠の上限['読みの行']} 字まで）: {l[:20]}")
        if _道具の都合の字.search(問い):
            赤.append(f"{id}: 道具・システムの都合を担当者に聞いている（オーナーに聞く）")
        for o in 選:
            if 記号の頭.match(o["見出し"]):
                赤.append(f"{id}: 選択肢に記号を付けない（中身の見出しで書く）: {o['見出し'][:20]}")
            if o["鍵"] not in ("other", "none") and not o["変わる事"]:
                赤.append(f"{id}: 選択肢「{o['見出し'][:20]}」にこの答えで変わる事が無い（変わる事 に 誰の・何が・いくら）")
        if any(_前の問いの字.search(x) for x in [問い, *分かる, *くわ]):
            赤.append(f"{id}: 前の問いの答えに寄りかかっている（要る事をこの問いの中に書く）")
        for s in [問い, *分かる]:
            if m := 記号で指す.search(s):
                赤.append(f"{id}: 記号「{m.group(0)}」で選択肢を指している（中身の言葉で書く）")
                break
        見える = [問い, *札, *分かる, *くわ, *(o["見出し"] for o in 選), *(o["変わる事"] for o in 選), *(o["添え書き"] for o in 選)]
        for w in 語たち:
            for s in 見える:
                if w in s:
                    赤.append(f"{id}: 内部の言葉「{w}」: {s[:40]}")
                    break
    当てる = [(i, 行) for i, 行 in enumerate(行たち, 1) if not _問いの記録だけの列(行) and _形(行) in 形たち]
    if 人の名 is not None:
        for i, 行 in enumerate(行たち, 1):
            for n in _写せる人(行):
                if not str(人の名.get(n) or 人の名.get(str(n).strip()) or "").strip():
                    赤.append(f"問い {i}（{str(行.get('問いの鍵', '')).strip() or '鍵なし'}）: 問いの人「{n}」の氏名が 名たち に無い（ページに番号を出さない）")
    for (i, 行), 型の赤 in zip(当てる, 問いの型の検査([行 for _, 行 in 当てる], 人の名)):
        id = f"問い {i}（{str(行.get('問いの鍵', '')).strip() or '鍵なし'}）"
        赤 += [f"{id}: {t}" for t in 型の赤 if f"{id}: {t}" not in 赤]
    return 赤


# ── HTML ──────────────────────────────────────────────────

def 版の字(支給月: str, 版: int, 支給の月=None) -> str:
    """答えに付く版（`__版__`・半角英数字と . _ -）。その組×支給月の配った版の番号と同じ: `2099.04-v2`。
    （前に分けて配った枚の答えは `2099.04-v2-1` の形で戻る＝`版の字の形` が読む）"""
    return f"{支給月の字.そろえる(支給月の名(支給月, 支給の月), '比べる')}-v{版}"


def _読んだ資料(入力: dict, 行たち: list[dict]) -> tuple[list[dict], list[str]]:
    """はじめの画面の読んだ資料の一覧 [{鍵, 名, 字, url, no_url, 置き場, 親}]。入力の `読んだ資料`（字か {名, 期間, 受け取った日,
    url, 置き場, 親, no_url}）に、
    問いが指すのに一覧に無い資料の名を足して知らせる。鍵は d1・d2… の順。"""
    資料, 知らせ = [], []
    for d in 入力.get("読んだ資料") or []:
        if not (isinstance(d, dict) or str(d).strip()):
            continue
        元 = qa.資料の元(d)   # 名・url・no_url・置き場・親 を組むのは 質問と回答.資料の元 の 1 か所
        添え = "・".join(str(d[k]).strip() for k in ("期間", "受け取った日") if isinstance(d, dict) and str(d.get(k) or "").strip())
        資料.append({**元, "字": 元["名"] + (f"（{添え}）" if 添え else "")})
    ある = {d["名"] for d in 資料}
    for 行 in 行たち:
        for 名 in _資料の名たち(行):
            if 名 not in ある:
                資料.append({**qa.資料の元(名), "字": 名})
                ある.add(名)
                知らせ.append(f"読んだ資料に「{名}」が無かったので一覧に足した（読んだ資料 に期間・受け取った日を付けて渡す）")
    # 資料のリンク: 読んだ資料にリンクが無ければ行の 資料の元（質問と回答を読み直した行＝置き場・親 まで持つ）から写す。
    # 資料の元 を持たない前の版の行は 資料のリンク の字から url・no_url だけ（置き場・親 は無い＝リンクの検査が赤で止める）
    for d in 資料:
        for 行 in 行たち:
            x = _行の資料の元(行).get(d["名"])
            if not x:
                continue
            if not (d["url"] or d["no_url"]):
                d.update({k: x[k] for k in ("url", "no_url", "置き場", "親")})
            elif d["url"] and d["url"] == x["url"]:   # 同じ file: 殻が渡さなかった 置き場・親 だけ行から埋める
                d.update({k: x[k] for k in ("置き場", "親") if not d[k]})
            break
    for i, d in enumerate(資料, 1):
        d["鍵"] = f"d{i}"
    return 資料, 知らせ


def _箱のid(入力: dict) -> frozenset:
    """殻が渡す `原本の箱のid`（この組×支給月の受け取った原本の箱＝型の口 `原本の箱の道` のフォルダの Drive の id。字か字の list）。"""
    v = 入力.get("原本の箱のid")
    if v is None:
        return frozenset()
    if isinstance(v, str):
        v = [v]
    if not isinstance(v, (list, tuple)) or not all(isinstance(x, str) for x in v):
        raise TypeError(f"原本の箱のid は Drive のフォルダの id の字か、字の list で渡す: {v!r}")
    return frozenset(x.strip() for x in v if x.strip())


def _箱のidが無い訳(組: str) -> str:
    return (f"原本の箱のid が無い（殻が Drive で読んだ、この組×支給月の受け取った原本の箱 {型.原本の箱の道(組)} の"
            "フォルダの id を 原本の箱のid に渡す）")


def _リンクの検査(資料: list[dict], 行たち: list[dict], 組: str, 箱のid: frozenset = frozenset()) -> list[str]:
    """問いが指す資料（資料・探した資料・根拠）のリンク: どれも url（Drive などの URL）か no_url（無い訳）を持つ。
    URL の形（https だけ・使ってよい字）はここで見ない（作った後の check.mjs の照らしは 2026-11-27 に畳んだ）。
    url を出せるのは受け取った原本の箱（型の口 `原本の箱の道`）の物だけ＝読んだ資料に 置き場（file の入ったフォルダの道）を渡し、
    箱の外（出す物・台帳・マスタ・確認事項・決まりの md など、こちらで作った物）か 置き場 の無い物のリンクは赤（2026-11-24・
    下書きのリンクがこちらで作った表を指していた）。置き場の道は殻の申し立てなので、値でも照らす: url の資料は 親（リンクの
    file が入っている Drive のフォルダの id）を持ち、それが殻の渡す 原本の箱のid のどれかと同じ時だけ通す（2026-11-30・
    道の字だけでは本当の親のフォルダを見ていなかった）。パックは Drive を開かない＝置き場・親・原本の箱のid は殻が Drive で読んで渡す。"""
    指す = {n for 行 in 行たち for n in [*_資料の名たち(行), *(e["資料"] for e in _根拠(行))]}
    赤 = []
    for d in 資料:
        if d["名"] in 指す and not d["url"] and not d["no_url"]:
            赤.append(f"読んだ資料「{d['名']}」にリンクが無い（url か、無い訳の no_url を渡す）")
        elif d["url"] and not 型.原本の箱か(d.get("置き場", ""), 組):
            赤.append(f"読んだ資料「{d['名']}」のリンクが受け取った原本の箱（{型.原本の箱の道(組)}）の物でない"
                     f"（置き場 {d.get('置き場') or '無し'}）。先方から受け取った原本の url と、その置き場を渡す。"
                     "原本が無ければ no_url に訳を書く")
        elif d["url"] and not d.get("親"):
            赤.append(f"読んだ資料「{d['名']}」に 親 が無い（リンクの file が入っている Drive のフォルダの id を、殻が Drive で読んで"
                     " 親 に渡す）")
        elif d["url"] and 箱のid and d["親"] not in 箱のid:
            赤.append(f"読んだ資料「{d['名']}」の 親 {d['親']} が 原本の箱のid（{'・'.join(sorted(箱のid))}）に無い＝リンクの file は"
                     f"受け取った原本の箱 {型.原本の箱の道(組)} に入っていない。箱の中の原本の url と親を渡すか、原本が無ければ no_url に訳を書く")
    if not 箱のid and any(d["url"] for d in 資料):
        赤.append(_箱のidが無い訳(組))
    return 赤


def _切り抜きの元の検査(資料: list[dict], 行たち: list[dict], 組: str, 箱のid: frozenset = frozenset()) -> list[str]:
    """切り抜き（ページに埋め込む data:image の絵）は受け取った原本から切った物だけ: どの切り抜きも 親（切り抜いた file が
    入っている Drive のフォルダの id）を持ち、それが 原本の箱のid のどれかと同じで、資料が url を持つならその資料の 親 と同じ
    （2026-11-30・絵の元を照らしていなかった＝こちらで作った表の切り抜きも通った）。"""
    親 = {d["名"]: d.get("親", "") for d in 資料 if d.get("url")}
    赤, 無い = [], False
    for i, 行 in enumerate(行たち, 1):
        id = f"問い {i}（{str(行.get('問いの鍵', '')).strip() or '鍵なし'}）"
        for c in 行.get("切り抜き") or []:
            名 = str(c.get("資料", "")).strip()
            c親 = str(c.get("親") or "").strip()
            if not c親:
                赤.append(f"{id}: 切り抜き（資料「{名}」）に 親 が無い（切り抜いた file が入っている Drive のフォルダの id を、"
                         "殻が Drive で読んで切り抜きの 親 に渡す）")
            elif not 箱のid:
                無い = True
            elif c親 not in 箱のid:
                赤.append(f"{id}: 切り抜き（資料「{名}」）の 親 {c親} が 原本の箱のid（{'・'.join(sorted(箱のid))}）に無い＝"
                         f"受け取った原本の箱 {型.原本の箱の道(組)} の file から切った絵でない。箱の中の原本から切り直す")
            elif 親.get(名) and 親[名] != c親:
                赤.append(f"{id}: 切り抜き（資料「{名}」）の 親 {c親} が読んだ資料「{名}」の 親 {親[名]} と違う"
                         "（同じ原本から切った絵を渡すか、切り抜きの資料を直す）")
    if 無い:
        赤.append(_箱のidが無い訳(組))
    return 赤


class _属性を集める(HTMLParser):
    """html の全ての要素の属性（名は小文字・引用符と = の前後の空白は parser が読む＝書き方の揺れで漏れない）。"""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.要素: list[tuple[str, dict]] = []

    def handle_starttag(self, tag, attrs):
        self.要素.append((tag, {k: (v or "").strip() for k, v in attrs}))

    handle_startendtag = handle_starttag


def _htmlのリンクの検査(html: str, 資料: list[dict]) -> list[str]:
    """LLM が書いた html のリンクを、作る が照らした資料（`_リンクの検査` を通った url）だけに限る。
    属性は HTMLParser で読む（大文字の名・一重引用符・= の前後の空白も同じに拾う）。どの属性でも外を指す値
    （http:・https:・// で始まる）は照らした資料の url のどれかと同じ／切り抜き・根拠・見つけた事が指す資料の鍵
    （data-doc・data-docs）は資料の一覧（li の data-doc と data-url を持つ物）の鍵のどれか。"""
    p = _属性を集める()
    p.feed(html)
    p.close()
    許す = {d["url"] for d in 資料 if d.get("url")}
    外 = sorted({v for _, a in p.要素 for v in a.values()
                if re.match(r"(?i)(https?:|//)", v) and v not in 許す})
    赤 = []
    if 外:
        赤.append(f"html に照らした読んだ資料に無いリンクが在る: {外}（読んだ資料 の url だけを書く）")
    一覧 = {a["data-doc"] for t, a in p.要素 if t == "li" and "data-doc" in a and "data-url" in a}
    指す = {k for _, a in p.要素 for n in ("data-doc", "data-docs") for k in a.get(n, "").split()} - 一覧
    if 指す:
        赤.append(f"html の data-doc・data-docs が資料の一覧（.docs の li[data-doc][data-url]）に無い鍵を指す: {sorted(指す)}")
    return 赤


_作るの鍵 = frozenset({"組", "会社", "組の会社たち", "支給月", "用", "問い", "今ある名", "履歴にある名", "支給の月", "宛先", "読んだ資料",
                      "原本の箱のid", "内部の言葉", "html", "表", "顧客ID", "出し直す",
                      "名たち", "お知らせ"})


def 作る(入力: dict) -> dict:
    """確認ページ 1 枚を照らして版と名を出す（字を書くのは LLM・道具は照らすだけ）。

    2 段で呼ぶ:
      1) html 無しで呼ぶ → 載せる問い（`問い`）・版・版の字・名を返し、`足りない` に「確認ページの html」を挙げる
         （何も組まない・赤は空＝照らしが通った 1 段目の答え・終わりの値 0）。LLM はこの `問い` の行ごとに qa-html の型で 1 枚を書き、`__版__` に 版の字 を入れる。
      2) LLM が書いた html を入力 `html` に入れて呼ぶ → 照らして通れば html をそのまま返す。
    照らす事: 問いの検査・リンクと切り抜きの元・毎月の最初の版の「その月だけの物」の問い（html の前に照らす）、
      qa-html の型の検査（check.mjs）・問いの鍵ごとの data-qkey（足りない鍵も余った鍵も赤）・hidden `__版__` が 版の字 と同じ・
      html の href・data-url が照らした読んだ資料の url だけで、data-doc・data-docs が資料の一覧の鍵を指す（`_htmlのリンクの検査`）。
    知らない鍵（畳んだ 差出人・連絡先 ほか）は赤にする。

    入力: 組・会社（管理表「会社」の 会社＝名の穴・版を数える単位・必ず渡す・無いと止まる）・組の会社たち（管理表「会社」のこの組の行の 会社 の全部・
          止めた会社も・必ず渡す＝名の会社の字を会社へ結ぶ `_誰の名`）・支給月・用（立ち上げ／毎月）・問い（質問と回答の行の list）・今ある名（置き場の名の並び）・履歴にある名
          （前の版の置き場 9_履歴/ の名の並び）＝2 つは必ず渡す（前の版が無ければ []・無いと止まる＝版は前の版の最大の次）・
          支給の月（会社の `支払.支給の月`・任意・無ければ既定の翌月で知らせ）・宛先（渡すなら artifact だけ）・
          読んだ資料（字か {名, 期間, 受け取った日, url, 置き場, 親, no_url} の list）・原本の箱のid・内部の言葉・html（どれも任意）。
          名たち（{NO: 氏名}・殻が Drive の原本から引く＝問いの人〔about・who〕を氏名で出す・名の無い NO は赤）・
          お知らせ（字の list・知らせ〔計算は確定・聞く値の無い物〕は問いにせずページのお知らせの節に出す・html にその字が無ければ赤）・
          表（質問と回答の格子たち）・顧客ID＝2 つそろうと、出し直す（`出し直しと新しい問い` の 出し直した鍵＋`新しい問いを書く` が返した 問い）の問いを 1_問い の前提から組んで載せる（`_載せる問い`・問い は渡さない）。
    返す物: 赤（空でなければ html は None・1 段目は空）・足りない（html が無い時だけ）・知らせ・版・版の字・名・下書きの名・置き場・前の版・
    前の版たち・問いの数・問い（載せる行たち）・問いの人（{問いの鍵: [氏名]}＝html の about・who に書く字）・お知らせ・
    部（{会社の決まり: 問いの数, 原本: 問いの数}）・html。"""
    if 知らない := sorted(set(入力) - _作るの鍵):
        raise ValueError(f"確認ページ.作る が知らない鍵: {知らない}（文はページの html に LLM が書く。使える鍵は {'・'.join(sorted(_作るの鍵))}）")
    組, 支給月, 用 = 入力["組"], 入力["支給月"], 入力["用"]
    if "会社" not in 入力:
        raise ValueError("確認ページ.作る の入力に 会社（管理表「会社」の この会社の 会社・名の穴）が無い＝組の名で名を付けない（組に会社が 2 つ以上在ると名が重なる）")
    if "組の会社たち" not in 入力:
        raise ValueError("確認ページ.作る の入力に 組の会社たち（管理表「会社」のこの組の行の 会社 の全部）が無い＝名の会社の字を会社へ結べない"
                         "（呼び名が変わる前の版を落として版を 1 から数え直す）")
    支給の月 = 入力.get("支給の月")
    知らせ = 支給月の名と知らせ(支給月, 支給の月)[1]
    if 用 not in 用たち:
        raise ValueError(f"用 {用!r} は {'・'.join(用たち)} のどれか")
    if 入力.get("宛先", 宛先) != 宛先:
        raise ValueError(f"宛先 {入力.get('宛先')!r} は {宛先} だけ（写す〔copy〕の置き先は畳んだ＝答えは確認のページの 1 本で戻る）")
    行たち, 載せた = _載せる問い(入力)
    if 載せた.get("赤"):
        return {"赤": 載せた["赤"], "知らせ": 知らせ, "html": None}
    版 = 次の版(組, 支給月, 入力.get("今ある名"), 入力.get("履歴にある名"), 支給の月, 会社=入力["会社"], 組の会社たち=入力["組の会社たち"])
    if 版["移す前の名"]:
        知らせ.append(f"{版['置き場']} に前の名 {版['移す前の名']!r} が在る（版は数えた）。{_片付け方(組)}")
    版の = 版の字(支給月, 版["版"], 支給の月)
    人の名 = dict(入力.get("名たち") or {})
    赤 = 問いの検査(行たち, (入力.get("内部の言葉") or ()), 人の名)
    お知らせ = 入力.get("お知らせ") or []
    if isinstance(お知らせ, str) or not all(isinstance(t, str) and t.strip() for t in お知らせ):
        赤.append("お知らせ は空でない字の list（1 つ 1 文・知らせは問いにしない）")
        お知らせ = []
    お知らせ = [t.strip() for t in お知らせ]
    for w in (w for w in (*既定の内部の言葉, *(入力.get("内部の言葉") or ())) if w):
        赤 += [f"お知らせ に内部の言葉「{w}」: {t[:40]}" for t in お知らせ if w in t]
    資料, 資料の知らせ = _読んだ資料(入力, 行たち)
    知らせ += 資料の知らせ
    箱のid = _箱のid(入力)
    赤 += _リンクの検査(資料, 行たち, 組, 箱のid)
    赤 += [x for x in _切り抜きの元の検査(資料, 行たち, 組, 箱のid) if x not in 赤]
    # 同じ月の次の版（配り直し）は前の版がその月だけの物の問いを持っている＝最初の版にだけ当てる
    if 用 == "毎月" and 版["版"] == 1 and not any(qa.その月だけの物か(行) for 行 in 行たち):
        赤.append(f"毎月の確認ページに「{qa.その月だけの物}」の問いが無い（初期設定/設問.py の その月だけの物の問い で起こして足す）")
    返す = {"知らせ": 知らせ, **版, "版の字": 版の, "問いの数": len(行たち), "問い": 行たち,
            "問いの人": {str(行.get("問いの鍵", "")).strip(): [_氏名(n, 人の名) for n in _写せる人(行)] for 行 in 行たち},
            "お知らせ": お知らせ, **載せた}
    if 赤:
        return {"赤": 赤, **返す, "html": None}
    html = 入力.get("html")
    if not isinstance(html, str) or not html.strip():
        # 1 段目は誤りでない＝赤を持たない（終わりの値 0）。次に要る物だけを 足りない に挙げる
        return {"赤": [], "足りない": [f"確認ページの html（LLM が qa-html の型で 問い の行ごとに書き、__版__ に {版の} を入れて html で渡す）"],
                **返す, "html": None}
    # LLM が書いた 1 枚を土台の検査に当てる（問いの字数・選択肢の字数ほかの上限は型の正本が持つ）
    赤 = [f"{t}（土台の qa-html の検査。この行が言う欄を html で直す。字数の上限を超えた問いは短くし、長い所は くわしく へ移す）"
         for t in 型の検査([html])[0]]
    要る鍵 = {_鍵(str(行["問いの鍵"]).strip()) for 行 in 行たち}
    在る鍵 = set(re.findall(r'<fieldset class="q" data-qkey="([^"]*)"', html))
    if 要る鍵 - 在る鍵:
        赤.append(f"html に問いの鍵の箱（data-qkey）が無い: {sorted(要る鍵 - 在る鍵)}（問い の行ごとに 1 箱書く）")
    if 在る鍵 - 要る鍵:
        赤.append(f"html に問いに無い鍵の箱（data-qkey）が在る: {sorted(在る鍵 - 要る鍵)}（問い の行だけを書く）")
    赤 += _htmlのリンクの検査(html, 資料)
    字 = re.sub(r"\s+", "", html_lib.unescape(re.sub(r"<[^>]*>", "", html)))
    if 無い := [t for t in お知らせ if re.sub(r"\s+", "", t) not in 字]:
        赤.append(f"html のお知らせの節に無い お知らせ: {[t[:40] for t in 無い]}（お知らせ を問いにせず 1 つずつ字のまま書く）")
    m = _版の項目の形.findall(html)
    if m != [版の]:
        赤.append(f"html の __版__ {m!r} が版の字 {版の!r} と違う（hidden の __版__ に {版の} を 1 つ入れる）")
    if 赤:
        return {"赤": 赤, **返す, "html": None}
    部 = {k: sum(1 for r in 行たち if qa.種類(r) == k) for k in qa.種類たち}
    return {"赤": [], **返す, "部": 部, "html": html}


def _載せる問い(入力: dict) -> tuple[list[dict], dict]:
    """作る が 1 枚に載せる問いの行たち。入力に 表（質問と回答の格子たち）と 顧客ID が在れば、行は 1_問い の前提からだけ組む
    （`出し直す問いの行たち`＝入力["出し直す"]＝`出し直しと新しい問い` の 出し直した鍵＋`新しい問いを書く` が返した 問い
    ＝1_問い へ書いた鍵）。表 を渡す時に 問い の行を渡せば赤＝ページの行の作り手は 1_問い の 1 つ（同じ鍵を行と表の 2 か所から
    渡さない）。→ (行たち, {出し直した鍵} か {赤})。
    表 も 顧客ID も無ければ渡した問いのまま（表を読まない呼び方＝Drive を開かない試し・立ち上げの初めの 1 枚）。片方だけは赤。"""
    新 = 入力.get("問い")
    if isinstance(新, list):   # 設問.まとめる の 閉じた 行（閉じた: True＝この読みで進めます）は問いに出さない
        新 = [r for r in 新 if not (isinstance(r, dict) and r.get("閉じた") is True)]
    if "表" not in 入力 and "顧客ID" not in 入力:
        return 新, {}
    if "表" not in 入力 or not str(入力.get("顧客ID") or "").strip():
        return [], {"赤": ["1_問い から問いを載せるには 表（質問と回答の格子たち）と 顧客ID の両方を渡す"]}
    if 新:
        return [], {"赤": ["表 を渡す 作る には 問い の行を渡さない（新しい問いは 新しい問いを書く で 1_問い へ書き、出し直す に"
                         " 出し直しと新しい問い の 出し直した鍵 と 新しい問いを書く が返した 問い の鍵を入れる＝行は 1_問い の前提から組む）"]}
    _, 行たち, 訳 = _出し直しの分け(qa.読む(入力["表"]), str(入力["顧客ID"]).strip(), 入力.get("出し直す") or (), (入力.get("内部の言葉") or ()))
    載せ = {"出し直した鍵": [r["問いの鍵"] for r in 行たち]}
    if 訳:   # 出し直せない問いは載せない（ほかは止めない）＝出し直し の口が「出し直し」で下げ、設問が組み直す
        載せ["出し直さなかった"] = {k: v for k, v in 訳.items()}
    return 行たち, 載せ


# ── 貼り戻し（qa-html/2 の答え → 質問と回答の行） ───────────────

def _受付番号を出す(回答日: str, p: dict) -> str:
    """JS が切られて受付番号が空で届いた時に、受ける側が同じ形 R<YYMMDD>-<英数 4 字> で出す（中身から決まる）。"""
    d = re.sub(r"\D", "", 回答日)[2:8]
    h = hashlib.sha1(json.dumps([p.get("answers"), p.get("supp"), p.get("free")], ensure_ascii=False, sort_keys=True).encode()).digest()
    字 = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"
    return f"R{d}-" + "".join(字[b % len(字)] for b in h[:4])


def _並び(v) -> list[str]:
    if v is None:
        return []
    if isinstance(v, (list, tuple)):
        return [str(x).strip() for x in v if str(x).strip()]
    return [str(v).strip()] if str(v).strip() else []


def _送信を読む(答え, 回答日: str, 鍵たち=()) -> tuple[dict | None, list[str]]:
    """1 送信 → qa-html/2 の形（answers・labels・supp・free・version・receipt）。読めなければ (None, 赤)。

    受ける物: qa-html/2 の JSON（dict・"form" つき）か写す形の貼り戻しの字（最後の行 `qa-json: {…}` を読む）の 2 つだけ。
    前の形の写し（qa-json の行が無い）は読まない。写しに qa-json の行が幾つもあれば最後の行。"""
    if isinstance(答え, str):
        m = re.findall(r"^qa-json: (\{.*\})[ \t\r]*$", 答え, re.M)
        if not m:
            return None, ["写しに qa-json の行が無い（前の形の確認ページの写しは読まない＝今の版で配り直して答えていただく）"]
        try:
            p = json.loads(m[-1])
        except json.JSONDecodeError as e:
            return None, [f"qa-json の行が JSON として読めない: {e}"]
    elif isinstance(答え, dict) and "form" in 答え:
        p = dict(答え)
    else:
        return None, [f"答えの形が読めない（{type(答え).__name__}）"]
    if p.get("form") != 答えの形:
        return None, [f"答えの形 {p.get('form')!r} は {答えの形} でない"]
    p = {**p, "answers": {str(k): _並び(v) for k, v in (p.get("answers") or {}).items()},
         "labels": {str(k): _並び(v) for k, v in (p.get("labels") or {}).items()},
         "supp": {str(k): str(v).strip() for k, v in (p.get("supp") or {}).items() if str(v).strip()},
         "free": str(p.get("free") or "").strip(), "version": str(p.get("version") or "").strip(),
         "receipt": str(p.get("receipt") or "").strip()}
    # 送信の印＝この送信の正本（原本の名・入っているかの照らし）。ページの受付番号か、無ければ中身の印（回答日に頼らない）
    p["印"] = p["receipt"] or "中身-" + hashlib.sha1(json.dumps(
        [p["answers"], p["supp"], p["free"]], ensure_ascii=False, sort_keys=True).encode()).hexdigest()[:8]
    if not p["receipt"]:
        p["receipt"] = _受付番号を出す(回答日, p)
    elif not 受付番号の形.fullmatch(p["receipt"]):
        return None, [f"受付番号 {p['receipt']!r} が R<YYMMDD>-<英数 4 字> でない"]
    return p, []


def _答えの語(行: dict, 値たち: list[str], 見出したち: list[str]) -> tuple[list[str], list[str]]:
    """選択肢の鍵 → 質問と回答に書く語。今の行の選択肢に無い鍵は、答えに付いた見出しで書いて知らせる。"""
    表 = {o["鍵"]: o["語"] for o in _選択肢(行)}
    語たち, 知らせ = [], []
    for i, v in enumerate(値たち):
        if v == 分からない:
            語たち.append(分からないの語)
        elif v in 表:
            語たち.append(表[v])
        else:
            見 = 見出したち[i] if i < len(見出したち) else v
            語たち.append(見)
            知らせ.append(f"問い {行['問いの鍵']}: 選択肢の鍵 {v!r} が今の問いに無い（見出し「{見}」のまま書いた）")
    return 語たち, 知らせ


_版の字の形 = re.compile(r"(?P<頭>.+)-v(?P<版>\d+)(?:-(?P<枚>\d+))?")
版の字の形 = _版の字の形


def 答えの版(答えの版の字, 今の版の字: str) -> tuple[bool, str]:
    """答えに付いた版の字と今配っている版の字（`版の字`）→ (古い版か, 赤)。
    同じ組×支給月で今より前の版・前に分けて配ったほかの枚の版・版の無い答えは古い版。今より新しい版・別の支給月の版は赤（配った版と取り違えた
    ＝新しい答えとして貼らない）。大小は番号で見る（字の同じか違うかだけで見ない）。"""
    今 = _版の字の形.fullmatch(str(今の版の字))
    答 = _版の字の形.fullmatch(str(答えの版の字 or ""))
    if not 答:
        return True, ""
    if 答["頭"] != 今["頭"]:
        return False, f"版 {答えの版の字} は今配っている版 {今の版の字} と別の支給月の版（その月の質問と回答へ貼る）"
    if int(答["版"]) > int(今["版"]):
        return False, f"版 {答えの版の字} は今配っている版 {今の版の字} より新しい（今の版の字を取り違えていないか）"
    return 答えの版の字 != 今の版の字, ""


def _問いの振り分け(行: dict, q) -> dict:
    """問いの JSON の行の選択肢（{見出し, 振り分け:[{対象, 反映先, 何を, 値, 効く月}]}）→ {選択肢の見出し: [振り分け]}。
    振り分けの無い選択肢（その他・分からない・ほかの答え など）は入らない＝その答えでは振り分けを書かず問いを開いたまま。"""
    out = {}
    for o in (行.get("選択肢") if isinstance(行.get("選択肢"), list) else []):
        if not isinstance(o, dict) or not isinstance(o.get("振り分け"), list):
            continue
        out[_選択肢の見出し(o)] = [qa.振り分け(q.鍵, str(f.get("顧客ID") or q.顧客ID), str(f.get("対象", "")), str(f.get("反映先", "")),
                             str(f.get("何を", "")), str(f.get("値", "")), str(f.get("効く月", "")))
                  for f in o["振り分け"] if isinstance(f, dict)]
    return out


def _選択肢の見出し(o: dict) -> str:
    """選択肢 → 振り分けを引く見出し（「（補足に…）」を落とす）。`_問いの振り分け` と `振り分けの崩れ` の 1 か所の読み。"""
    return qa.選択肢の見出し(o)


def _見出しの崩れ(鍵: str, 選) -> list[str]:
    """選択肢の並び → 振り分けを持つ選択肢の見出し（`_選択肢の見出し`）が空かほかと同じ訳たち。`_問いの振り分け` は見出しで引くので、
    同じ見出しは後の選択肢が前の振り分けを黙って上書きし、空の見出しは選べない。"""
    訳, 見た = [], set()
    for i, o in enumerate(選 if isinstance(選, list) else [], 1):
        if not (isinstance(o, dict) and isinstance(o.get("振り分け"), list)):
            continue
        見 = _選択肢の見出し(o)
        if not 見:
            訳.append(f"問い {鍵} の選択肢 {i} つ目は振り分けを持つのに見出しが空。通すには、問いの JSON のその選択肢に見出しを書く")
        elif 見 in 見た:
            訳.append(f"問い {鍵} の振り分けを持つ選択肢の見出し「{見}」が 2 つある（後の選択肢が前の振り分けを上書きする）。"
                      f"通すには、問いの JSON の選択肢の見出しを互いに違う字にする")
        見た.add(見)
    return 訳


def 振り分けの崩れ(行: dict) -> list[str]:
    """問いの JSON の行 → 選択肢の振り分けの形の崩れの訳たち（空＝崩れ無し）。選択肢が並びでない・振り分けを持つ選択肢と並ぶ選択肢が {見出し, 振り分け} でない（どれも持たない字だけの選択肢は崩れでない）・
    振り分けが並びでない・振り分けの 1 つが {対象, 反映先, …} でない・振り分けを持つ選択肢の見出し（`_選択肢の見出し`）が空か
    ほかの選択肢と同じ（見出しで引くので後の選択肢が前を黙って上書きする）、を拾う。黙って読み飛ばすと残りの選択肢の人だけに絞れて
    止まるべき人が通るので、崩れた行は `問いの検査` が赤にし `選択肢の振り分け` が拒む（候補の行に書かない）。"""
    鍵 = str(行.get("問いの鍵") or "").strip()
    選 = 行.get("選択肢")
    if 選 is None:
        return []
    if not isinstance(選, list):
        return [f"問い {鍵} の選択肢が並びでない（{type(選).__name__}）。通すには、問いの JSON の 選択肢 を [{{見出し, 振り分け}}] の並びに直す"]
    if not any(isinstance(o, dict) and "振り分け" in o for o in 選):
        return []   # どの選択肢も振り分けを持たない（字だけの選択肢を含む）＝振り分けの無い問い（崩れでない・答えの無い時は会社を止める）
    訳 = _見出しの崩れ(鍵, 選)
    for i, o in enumerate(選, 1):
        if not isinstance(o, dict):
            訳.append(f"問い {鍵} の選択肢 {i} つ目が {{見出し, 振り分け}} でない。通すには、問いの JSON のその選択肢を直す")
            continue
        f = o.get("振り分け")
        if f is None:
            continue
        if not isinstance(f, list):
            訳.append(f"問い {鍵} の選択肢「{o.get('見出し', '')}」の 振り分け が並びでない。通すには、[{{対象, 反映先, 何を, 値, 効く月}}] の並びに直す")
        elif not all(isinstance(x, dict) for x in f):
            訳.append(f"問い {鍵} の選択肢「{o.get('見出し', '')}」の 振り分け に {{対象, 反映先, …}} でない物がある。通すには、その 1 つを直す")
        else:
            for x in f:   # マスタの先は今の型の 1 つのセルを指す（列の無い 支給控除の項目 の前の形・型に無い列は書き戻せない）
                if t := qa.マスタの列の外の訳(str(x.get("反映先") or ""), str(x.get("何を") or "")):
                    訳.append(f"問い {鍵} の選択肢「{o.get('見出し', '')}」の振り分けの先が読めない（{t}）。通すには、反映先・何を を直す")
                # 値の形・会社の値を社員で指す崩れは、候補の行を書く口（`質問と回答._候補の振り分けの外`）と同じ 1 か所で照らす
                elif t := qa.振り分けの形の訳(qa.振り分け(鍵, "", str(x.get("対象") or ""), str(x.get("反映先") or ""),
                                                      str(x.get("何を") or ""), str(x.get("値") or ""), str(x.get("効く月") or ""))):
                    訳.append(f"問い {鍵} の選択肢「{o.get('見出し', '')}」の振り分けが書けない（{t}）。通すには、対象・値 を直す")
    return 訳 + 後回しの効く月の崩れ(行)


def 後回しの効く月の崩れ(行: dict) -> list[str]:
    """後回しの問い（まとまり later＝まだ起きていない場面・先に決めておきたい事）の選択肢の振り分けの 効く月 の崩れ（空＝崩れ無し）。
    反映しない でない振り分けは、効く月が問いの支給月より後（来月以降）でなければ赤: 空と今月以前は今月に効くと読まれ（U5）、
    答えの無い間その対象が今月から止まる（U4）。効く月の読めない字も赤。反映しない の振り分け（起きた時に確かめる）は月を見ない。
    `問いの検査` と `選択肢の振り分け`（候補の行を書く口）が `振り分けの崩れ` を通して同じこれで止める。"""
    if qa.まとまり(行) != "later" or not isinstance(行.get("選択肢"), list):
        return []
    鍵 = str(行.get("問いの鍵") or "").strip()
    今月 = qa.月の形(行.get("支給月"))
    訳 = []
    for o in 行["選択肢"]:
        for x in (o.get("振り分け") if isinstance(o, dict) and isinstance(o.get("振り分け"), list) else ()):
            if not isinstance(x, dict) or str(x.get("反映先") or "").strip() == qa.反映しない:
                continue
            効く = qa.月の形(x.get("効く月"))
            if not re.fullmatch(r"\d{4}-\d{2}", 今月 or ""):
                訳.append(f"問い {鍵} は後回しの問いなのに 支給月「{行.get('支給月', '')}」が読めない＝振り分けの効く月を照らせない。通すには、問いの行の 支給月 を書く")
                return 訳
            if not re.fullmatch(r"\d{4}-\d{2}", 効く) or 効く <= 今月:
                訳.append(f"問い {鍵} は後回しの問い（先に決めておきたい事）なのに、選択肢「{o.get('見出し', '')}」の振り分け"
                          f"（{x.get('反映先', '')}）の 効く月「{x.get('効く月', '')}」が来月以降でない（空と今月以前は今月に効き、答えるまで"
                          f"今月が止まる）。通すには、効く月を {今月} より後の月（YYYY-MM）にするか、反映しない の振り分けにする")
    return 訳


def 選択肢の振り分け(行: dict, 顧客ID: str) -> dict:
    """問いの JSON の 1 行 → `質問と回答.問いを足す` へ渡す {選択肢の見出し: [振り分け]}（問いの振り分けの
    正本は 1_問い の 前提 の 振り分けの候補＝確認ページには持たない）。振り分けの形が崩れた行（`振り分けの崩れ`）は ValueError＝崩れた候補を書かない
    （`問いの検査` も同じ崩れを赤にする＝作る の前に止まる）。鍵は `問いを足す` が振る鍵にそろえ直す。"""
    if 崩 := 振り分けの崩れ(行):
        raise ValueError("問いの振り分けの形が崩れている（候補の行を書かない）: " + "／".join(崩))
    鍵 = str(行.get("問いの鍵") or "").strip()
    return _問いの振り分け(行, SimpleNamespace(鍵=鍵, 顧客ID=str(顧客ID or "").strip()))


# ── 人の答え（調べの記録の 方法＝答え の行）を読む ─────────────────
# 人の答えは本 マスタの変更の記録 の 11_調べの記録 の行（方法＝答え・出所.場所＝問いの鍵・出所.原文＝答えの原文・出所.資料＝答えの
# 原本へのリンク・日付＝回答日・資料の版＝受付番号）。読みは `質問と回答.答えの行たち` の 1 か所（芯の行の並び）。


def 答えの行たち(今の表) -> list[dict]:
    """質問と回答の今の表（格子たち か 質問と回答.読む の表）→ 人の答えの行（芯の行・方法＝答え）。"""
    return qa.答えの行たち(_読んだ表(今の表))


def _答えた問いの鍵(行: dict) -> str:
    return str((行.get("出所") or {}).get("場所") or "").strip()


def 問いの候補(q) -> dict:
    """1_問い の 1 問 → 前提 の 振り分けの候補 {見出し: [{対象, 書き先, 何を, 値, 効く月}]}。前提が無い・読めない・候補の無い問いは {}。"""
    try:
        c = qa.前提を読む(q).get("振り分けの候補")
    except ValueError:
        return {}
    return {str(k): [dict(f) for f in v if isinstance(f, dict)] for k, v in c.items() if isinstance(v, list)} \
        if isinstance(c, dict) else {}


def _読んだ表(今の表):
    """格子たち（{タブの名: 格子}）なら 質問と回答.読む で読む。読んだ表はそのまま。"""
    return qa.読む(今の表) if isinstance(今の表, dict) else 今の表


def _出し直す行(q) -> tuple[dict | None, list[str]]:
    """1_問い の 1 問 → (確認ページへ渡す問いの行, 訳)。前提が無い・読めない問いは (None, 訳)。選択肢の 振り分け は 前提 の
    振り分けの候補 から戻す（書き先 → ページの 反映先）。"""
    try:
        d = qa.前提を読む(q)
    except ValueError as e:
        return None, [str(e)]
    候補 = d.pop("振り分けの候補", None)
    候補 = 候補 if isinstance(候補, dict) else {}
    行 = {**d, "問いの鍵": q.鍵, "質問": q.文, "範囲": q.範囲, "聞いた日": q.聞いた日,
         "支給月": q.聞いた支給月}
    if 仕事 := getattr(q, "仕事", ""):
        行["仕事"] = 仕事
    try:
        月ごと = qa._問いの月ごと(q)
    except ValueError as e:
        return None, [str(e)]
    if 月ごと is not None:
        行["月ごと"] = 月ごと
    見出したち = 行.get("選択肢")
    if 見出したち is not None:
        選, 見た = [], set()
        for h in 見出したち:
            h = {k: v for k, v in h.items() if k != qa.振り分けあり} if isinstance(h, dict) else {"見出し": h}
            k = _選択肢の見出し(h)
            if k in 候補:
                見た.add(k)
                h = {**h, "振り分け": [{"対象": f.get("対象", ""), "反映先": f.get("書き先", ""), "何を": f.get("何を", ""),
                                     "値": f.get("値", ""), "効く月": f.get("効く月", "")} for f in 候補[k]]}
            選.append(h)
        行["選択肢"] = 選
        if 外 := sorted(set(候補) - 見た):
            return None, [f"問い {q.鍵} の 振り分けの候補 の見出し（{'・'.join(外)}）が前提の選択肢に無い（選べない候補）"]
    return 行, []


# 問いの検査 の赤の頭（問い <何番目>（<鍵>）: ）＝赤を行ごとに分ける時に読む
_問いの赤の番 = re.compile(r"^問い (\d+)（[^）]*）: ")


def 問いごとの赤(行たち: list[dict], 内部の言葉: list[str] | tuple = ()) -> list[list[str]]:
    """`問いの検査`（作る が照らす問いの形の決まりの 1 か所・check.mjs も 1 回で当てる）の赤を問いの行ごとに分ける（頭の
    「問い <番>（<鍵>）: 」は外す）。空の並び＝その行は通る。`設問.まとめる` と `出し直せない訳たち` はこれで照らす
    ＝作る が赤にする形と同じ物だけを返す（決まりを写さない）。どの行にも結ばない赤は全部の行に付ける（通ったと言わない）。"""
    if not 行たち:
        return []
    out: list[list[str]] = [[] for _ in 行たち]
    for x in 問いの検査(list(行たち), 内部の言葉):
        if (m := _問いの赤の番.match(x)) and 1 <= int(m.group(1)) <= len(行たち):
            out[int(m.group(1)) - 1].append(x[m.end():])
        else:
            for r in out:
                r.append(x)
    return out


def 出し直せない訳たち(qs, 内部の言葉: list[str] | tuple = ()) -> dict[str, list[str]]:
    """1_問い の問いたち → {鍵: 出し直せない訳}（訳の無い問いは載らない）。出し直すかの判定の 1 か所＝`出し直す問いの行たち`（作る）が
    赤にする物と、`設問.まとめる` が出し直しに載せず設問の種へ戻す物は同じ。訳は 2 つ:
    前提が無い・読めない・月ごとが読めない・前提の選択肢と 振り分けの候補 が合わない（`_出し直す行`）と、前提から組み直した問いの行が
    `問いの検査`（作る が当てる形の決まり・check.mjs の札の数など）を通らない事（`問いごとの赤`・全部を 1 回で照らす）。"""
    訳: dict[str, list[str]] = {}
    組んだ = []
    for q in qs:
        行, e = _出し直す行(q)
        if e:
            訳[q.鍵] = e
        else:
            組んだ.append((q.鍵, 行))
    for (鍵, _), 赤 in zip(組んだ, 問いごとの赤([行 for _, 行 in 組んだ], 内部の言葉)):
        if 赤:
            訳[鍵] = [f"問い {鍵} の前提から組んだ行が問いの形の検査を通らない（{x}）" for x in 赤]
    return 訳


def 出し直せない訳(q, 内部の言葉: list[str] | tuple = ()) -> list[str]:
    """1_問い の 1 問を出し直せない訳（`出し直せない訳たち` の 1 問だけ）。空＝出し直せる。"""
    return 出し直せない訳たち([q], 内部の言葉).get(q.鍵, [])


def _範囲(v) -> tuple:
    """問いの行・1_問い の「範囲」（種.範囲の字 の形の字か、その JSON の並び）→ 種.範囲 の組。正本の読み口は 種.範囲を読む の 1 つ。"""
    return 種.範囲を読む(v if isinstance(v, str) else json.dumps(v or [], ensure_ascii=False))


def _出し直しの分け(今の表, 顧客ID: str, 出し直す鍵たち=(), 内部の言葉: list[str] | tuple = ()) -> tuple[list, list[dict], dict]:
    """出し直す鍵の問い（顧客ID の会社・取り下げていない物）→ (出す問いたち, 出す行たち, {出し直せない鍵: 訳})。"""
    鍵たち = {str(k).strip() for k in 出し直す鍵たち or () if str(k).strip()}
    qs = [q for q in _読んだ表(今の表).問いたち if q.鍵 in 鍵たち and not qa.取り下げか(q)
          and qa._社字(q.顧客ID) == qa._社字(顧客ID)]
    訳 = 出し直せない訳たち(qs, 内部の言葉)
    出す = [q for q in qs if q.鍵 not in 訳]
    return 出す, [_出し直す行(q)[0] for q in 出す], 訳


def 出し直す問いの行たち(今の表, 顧客ID: str, 出し直す鍵たち=(), 内部の言葉: list[str] | tuple = ()) -> list[dict]:
    """`設問.まとめる` の 出し直す の鍵のうち、顧客ID の会社の取り下げていない問い → 確認ページへ渡す問いの行たち（`作る` の 入力["問い"]）。
    前提（対象・理由・資料・場所・AIの読み・くわしく など）の正本は 1_問い の列 前提 だけ＝ほかの版のページ・手元の写しから組まない。
    鍵・文・範囲・聞いた日・支給月・仕事・月ごと は 1_問い のほかの列から、選択肢の振り分けは 前提 の 振り分けの候補 から戻す。
    出し直せない問い（`出し直せない訳たち`＝`設問.まとめる` が出し直しに載せない物と同じ判定）は載せない（ほかの問いは止めない）＝
    `出し直しと新しい問い` がそれを「出し直し」で下げ、設問が種から組み直して新しく聞く。"""
    return _出し直しの分け(今の表, 顧客ID, 出し直す鍵たち, 内部の言葉)[1]


def 出し直しと新しい問い(今の表, 顧客ID: str, 新しい行たち: list[dict] | None = None, 出し直す鍵たち=(),
                    内部の言葉: list[str] | tuple = (), 今日: str = "") -> dict:
    """出し直す問いと新しい問いの行たちを 1 枚の確認ページの問いにまとめる（問いの輪 ②c・H9）。
    → {問い: 出し直す行＋新しい行, 出し直した鍵, 新しい鍵, 寄せた鍵: {新しい鍵: 寄せた先の鍵}, 下げる: [{鍵, 訳, 手順}]}。
    - 新しい行の範囲を出し直す問いの範囲が全部覆う（`種.範囲.覆うか`＝誰・項目が同じで期間を含む・そっくり同じも）なら、
      その問いに寄せる（新しく足さない）。誰は `種.答える誰` の段で比べる＝会社の決まりは人が違っても同じ会社の欄で寄る。
    - 一部だけ寄る（`種.範囲.寄るか`＝誰・項目が同じで期間が重なる）なら、新しい行（残りを組み直した問い）を聞き、元の問いは
      「出し直し」で下げる（H9・止めない）。
    - 出し直せない問い（`出し直せない訳たち`）も「出し直し」で下げる（ほかの問いは止めない・設問が種から組み直す）。
    下げる手順は `質問と回答.取り下げる`（取り下げ の列へ「今日 出し直し」・位置は読んだ今の表の見出しから名で出す）。下げる問いがあって 今日（YYYY-MM-DD）が無ければ ValueError。
    新しい行の鍵が既に 1_問い に在れば ValueError（出し直す問いは 1_問い から戻す＝新しい行として 2 つ目を足さない）。"""
    出すq, 出す, 訳 = _出し直しの分け(今の表, 顧客ID, 出し直す鍵たち, 内部の言葉)
    在る = qa.使った鍵たち(_読んだ表(今の表))   # ほかの組の問いが使った鍵も（表.ほかの組の鍵）
    新 = list(新しい行たち or [])
    重 = [str(r.get("問いの鍵", "")).strip() for r in 新 if str(r.get("問いの鍵", "")).strip() in 在る]
    if 重:
        raise ValueError(f"新しい問いの鍵 {'・'.join(重)} は既に 1_問い に在る（聞いた問いは 1_問い から出し直す・取り下げた問いは出さない。書いた後のページは 作る の 出し直す へ鍵で渡す）")
    出す範囲 = {q.鍵: _範囲(q.範囲) for q in 出すq}
    寄せた, 組み直した = {}, set()
    for r in 新:
        rs = _範囲(r.get("範囲"))
        for k, qs in 出す範囲.items():
            if rs and all(any(b.覆うか(a) for b in qs) for a in rs):   # 出し直す問いが新しい範囲を全部覆う（同じも含む）
                寄せた[str(r.get("問いの鍵", "")).strip()] = k
                break
            if any(a.寄るか(b) for a in rs for b in qs):
                組み直した.add(k)
    新 = [r for r in 新 if str(r.get("問いの鍵", "")).strip() not in 寄せた]
    組み直した -= set(寄せた.values())
    下げる鍵 = [*訳, *sorted(組み直した)]
    if 下げる鍵 and not re.fullmatch(r"\d{4}-\d{2}-\d{2}", str(今日 or "")):
        raise ValueError(f"問い {'・'.join(下げる鍵)} を「出し直し」で下げるには 今日（YYYY-MM-DD）を渡す")
    表の問い = {q.鍵: q for q in _読んだ表(今の表).問いたち}
    下げる = [{"鍵": k, "訳": "出し直し", "手順": qa.取り下げる(表の問い[k], f"{今日} 出し直し")} for k in 下げる鍵]
    出す = [r for r in 出す if r["問いの鍵"] not in 組み直した]
    return {"問い": 出す + 新, "出し直した鍵": [r["問いの鍵"] for r in 出す],
            "新しい鍵": [str(r.get("問いの鍵", "")).strip() for r in 新], "寄せた鍵": 寄せた, "下げる": 下げる}


def 振り分けの候補(行: dict, 顧客ID: str = "") -> dict:
    """問いの JSON の 1 行 → 1_問い の 前提 に持つ 振り分けの候補 {選択肢の見出し: [{対象, 書き先, 何を, 値, 効く月}]}
    （`質問と回答.答えの行を組む` が 選んだ見出し で引く正本・docs/設計/答えの表.md §3）。ページの選択肢の 振り分け の 反映先 は
    調べの記録の答えの行の 項目 の字で持つ。振り分けの形が崩れた行（`振り分けの崩れ`）は ValueError＝崩れた候補を前提に書かない。"""
    if 崩 := 振り分けの崩れ(行):
        raise ValueError("問いの振り分けの形が崩れている（振り分けの候補を書かない）: " + "／".join(崩))
    out = {}
    for o in (行.get("選択肢") if isinstance(行.get("選択肢"), list) else []):
        if isinstance(o, dict) and isinstance(o.get("振り分け"), list):
            out[_選択肢の見出し(o)] = [{"対象": str(f.get("対象", "")), "書き先": str(f.get("反映先", "")),
                                    "何を": str(f.get("何を", "")), "値": str(f.get("値", "")),
                                    "効く月": str(f.get("効く月", ""))} for f in o["振り分け"] if isinstance(f, dict)]
    return out


def _前提へ候補を入れた行(行: dict, 顧客ID: str) -> dict:
    """問いの行 → 選択肢から 振り分け を外し、`振り分けの候補` を頭の鍵に置いた行（`質問と回答.前提の字` がそのまま 前提 へ写す）。
    振り分けの正本は 1_問い の 前提 だけ（別のタブに候補の行を書かない）。"""
    候補 = 振り分けの候補(行, 顧客ID)
    r = dict(行)
    if isinstance(行.get("選択肢"), list):
        r["選択肢"] = [{k: v for k, v in o.items() if k != "振り分け"} if isinstance(o, dict) else o for o in 行["選択肢"]]
    if 候補:
        r["振り分けの候補"] = 候補
    return r


def 新しい問いを書く(今の表, 顧客ID: str, 問いの行たち: list[dict], 聞いた支給月: str, 聞いた日: str,
               内部の言葉: list[str] | tuple = ()) -> dict:
    """`出し直しと新しい問い` の 新しい鍵 の行たち（`設問.まとめる` が返した問いの行）を 1_問い へ書く 1 本の口（問いが生まれる所は
    どこも ここを通す）。選択肢の振り分けは `振り分けの候補` にして 前提 に持つ（別のタブへは書かない）。→ {問い: 足した問いの鍵, 手順: 書く手順}。
    書く前に確認ページの検査（`問いの検査`＝`作る` が当てる物と同じ 1 つの正本）を通す: 前提の欠けた問い・決まりの外の問いは
    1_問い に生まれない（書いてから 作る で赤になり、開いた問いとして 出し直す に残り続ける形を持たない）。
    1 問でも赤・決まりの外なら ValueError（1 つも書かない）。"""
    if 赤 := 問いの検査(list(問いの行たち or []), 内部の言葉):
        raise ValueError("確認ページの検査が赤の問いは 1_問い へ書かない（設問.まとめる の入力を直して作り直す）: " + " / ".join(赤))
    足すたち = []
    for r in 問いの行たち or []:
        行 = _前提へ候補を入れた行(r, 顧客ID)
        足すたち.append({"文": 行.get("質問", ""), "問いの行": 行, "鍵": str(行.get("問いの鍵") or "").strip() or None})
    qs, 手順 = qa.問いたちを足す(今の表, 顧客ID, 聞いた支給月, 聞いた日, "", 足すたち)   # リンクは空で書く（③a・リンクは差し替えの口が書く）
    return {"問い": [q.鍵 for q in qs], "手順": 手順}


def _原本の字(答え) -> str:
    """届いた 1 送信を手を加えずに字にする（写しの字はそのまま・JSON は JSON の字）。"""
    return 答え if isinstance(答え, str) else json.dumps(答え, ensure_ascii=False, indent=1, sort_keys=True)


def 貼り戻し(格子たち: dict, 問いの行たち: list[dict], 答え, 回答日: str, 版: str, *,
         受領情報: dict | None = None, 原本の本文たち: dict | None = None) -> dict:
    """確認ページの答え（qa-html/2）→ 届いた答えの原本と、窓の LLM へ渡す答えの原文（docs/設計/答えの表.md §3）。ここは
    Drive へ書かない・選んだ見出しを値にしない（値にしてマスタ・確定した勤怠へ書くのは窓の LLM＝月次/口.py の 答えを書く＝証拠の行も同じ 1 本）。`答えを渡す` が 原本を受ける を呼んで原本のリンクを付ける。

    格子たち＝質問と回答の今のタブ（1_問い・調べの記録）。問いの行たち＝その確認ページを `作る` に渡した問いの JSON の行
    （選択肢の鍵を答えの語に戻す・`年度` を写すためだけに読む）。答え＝1 送信か送信の並び（古い順）。版＝今配っている版の字。
    受領情報＝{受付番号: {訂正元: {問いの鍵: 答えの番号（か 1 つの並び）}, 効く月: {問いの鍵: YYYY-MM}}}（原本に明記された物だけ）。
    原本の本文たち＝{受付番号: 既存の原本本文}（再送の中身を照らす時）。

    返す物:
    - 原本たち: [{印, 名: `答え_<印>.txt`, 本文}]＝新しい送信ごとに 1 つ＝`原本を受ける` へ渡す物（手を加えない送信の字）。
    - 原本だけ: [{問いの鍵, 原本の印, 答えの原文, 受付番号, 回答日, 効く月?, 訂正する番号?, 年度?, 原本のリンク?}]＝窓の LLM が
      原文を読んで値を決める答え（選んだ見出しも、ひとことも、その他・分からないも同じ）。受付たち・全体の補足・知らせ・赤
      （1 送信でも読めなければ 0）。
    取り下げた問いへの答えは入れず知らせる。同じ送信（受付番号・無ければ中身の印）の答えの行（方法＝答え・資料の版＝受付番号）が既に 調べの記録 に在れば、行の在る問いは渡さない。"""
    空 = {"受付たち": [], "原本たち": [], "原本だけ": [], "全体の補足": "", "知らせ": [], "赤": []}
    if not isinstance(版, str) or not _版の字の形.fullmatch(版):
        return {**空, "赤": [f"今配っている版の字（版の字 `YYYY.MM-v<n>`・前に分けて配った枚は `…-v<n>-<枚>`）を 版 で渡す（受けた物: {版!r}）"]}
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", str(回答日)):
        return {**空, "赤": [f"回答日 {回答日!r} は YYYY-MM-DD でない"]}
    t = qa.読む(格子たち)
    問いたち = {_鍵(q.鍵): q for q in t.問いたち if q.鍵}
    if len(問いたち) != sum(bool(q.鍵) for q in t.問いたち):
        return {**空, "赤": ["質問と回答に同じ問いの鍵が複数ある（下の行で選ばない）"]}
    受領情報, 原本の本文たち = 受領情報 or {}, dict(原本の本文たち or {})
    元の行 = {}
    for r in 問いの行たち or []:
        if k := str(r.get("問いの鍵") or "").strip():
            元の行[_鍵(k)] = r
    送信の鍵 = {}   # 送信の印（原本の名の印か受付番号）→ 調べの記録に答えの行の在る問いの鍵たち
    送信のリンク = {}
    for r in 答えの行たち(t):
        リンク = str(r["出所"].get("資料") or "")
        for 印 in {qa.原本の名の送信(リンク), str(r.get("資料の版") or "").strip()} - {"", None}:
            送信の鍵.setdefault(印, set()).add(_答えた問いの鍵(r))
            送信のリンク.setdefault(印, リンク)
    送信たち = 答え if isinstance(答え, list) else [答え]
    赤, 知らせ, 受付たち, 原本たち, 原本だけ, 全体 = [], [], [], [], [], []
    for 答 in 送信たち:
        p, r = _送信を読む(答, 回答日, 問いたち)
        if r:
            赤 += r
            continue
        外 = [k for k in (*p["answers"], *p["supp"]) if k not in 問いたち]
        if 外:
            赤.append(f"受付 {p['receipt']}: 質問と回答の 問い に無い鍵 {sorted(set(外))}")
            continue
        古い, 版の赤 = 答えの版(p["version"], 版)
        if 版の赤:
            赤.append(f"受付 {p['receipt']}: {版の赤}")
            continue
        再送 = p["印"] in 送信の鍵 or p["receipt"] in 送信の鍵 or any(x["印"] == p["印"] for x in 原本たち)
        情報 = 受領情報.get(p["印"], 受領情報.get(p["receipt"], {}))
        if (not isinstance(情報, dict) or set(情報) - {"訂正元", "効く月"}
                or any(not isinstance(情報.get(k, {}), dict) for k in ("訂正元", "効く月"))):
            赤.append(f"受付 {p['receipt']}: 受領情報は訂正元・効く月の dict で渡す")
            continue
        if 再送:
            # 受付番号だけでは同じ内容とは限らない。記録済みの原本の本文を必ず照らす。
            昔 = 原本の本文たち.get(p["印"], 原本の本文たち.get(p["receipt"]))
            if 昔 is not None:
                old, errs = _送信を読む(昔, 回答日, 問いたち)
                if errs or any(old.get(k) != p.get(k) for k in ("answers", "supp", "free", "version")):
                    赤.append(f"受付 {p['receipt']}: 同じ受領原本に異なる内容がある（別の受付として保存する）")
                    continue
            elif p["free"]:
                赤.append(f"受付 {p['receipt']}: 全体の補足を持つ再送は、既存の原本本文も渡して照らす")
                continue
        else:
            受付たち.append({"受付番号": p["receipt"], "版": p["version"], "古い版": 古い, "回答日": 回答日})
            原本たち.append({"印": p["印"], "名": qa.原本の名(回答日, _原本の字(答), p["印"]), "本文": _原本の字(答)})
            if p["free"]:
                全体.append(p["free"])
        原本の本文たち[p["印"]] = 答
        済んだ鍵 = 送信の鍵.get(p["印"], set()) | 送信の鍵.get(p["receipt"], set())
        if any(x["印"] == p["印"] for x in 原本たち):   # この貼りの中で同じ送信が 2 度＝前の分で頼んだ・原本だけにした問いは済み
            済んだ鍵 = 済んだ鍵 | {x["問いの鍵"] for x in 原本だけ if x["原本の印"] == p["印"]}
        受ける鍵 = {q.鍵 for k, q in 問いたち.items() if p["answers"].get(k) or p["supp"].get(k)}
        if 再送 and 済んだ鍵 - 受ける鍵:
            赤.append(f"受付 {p['receipt']}: 同じ受付から記録済みの問いの答えが消えている")
            continue
        この送信 = []
        for 鍵, q in 問いたち.items():
            値たち, s = p["answers"].get(鍵, []), p["supp"].get(鍵, "")
            if not 値たち and not s:
                continue
            if qa.取り下げか(q):   # 閉じた問い（下げた・答えを書いて閉じた）＝答えを受け付けない（開き直さない）
                知らせ.append(f"問い {q.鍵} は閉じた（{q.取り下げ}）＝受付 {p['receipt']} の答えは入れない（下げた問いを受けるなら "
                            "`月次/問いの取り下げ.py` の口 戻す で戻してから同じ受付を貼り戻す・答えを書いて閉じた問いの直しは "
                            "`月次/口.py 答えを書く` で同じ問いの鍵へ書く）")
                continue
            if q.鍵 in 済んだ鍵:
                continue   # この送信の答えの行がもう 調べの記録 に在る
            行 = {**元の行.get(鍵, {}), "問いの鍵": q.鍵}
            見出したち, k = _答えの語(行, 値たち, p["labels"].get(鍵, []))
            知らせ += k
            回答 = "\n".join(x for x in ["、".join(見出したち), s] if x)
            訂正 = (情報.get("訂正元") or {}).get(q.鍵, (情報.get("訂正元") or {}).get(鍵))
            if isinstance(訂正, list):
                if len(訂正) > 1:
                    赤.append(f"受付 {p['receipt']}・問い {q.鍵}: 訂正元が {len(訂正)} つ（答えを書く は 1 つの 訂正する番号 を受ける）")
                    continue
                訂正 = 訂正[0] if 訂正 else ""
            月 = str((情報.get("効く月") or {}).get(q.鍵, (情報.get("効く月") or {}).get(鍵, "")) or "")
            年度 = str(行.get("年度") or "").strip()
            # 選んだ見出しを値にしない（値にしてマスタ・確定した勤怠へ書くのは窓の LLM＝月次/口.py の 答えを書く）
            x = {"問いの鍵": q.鍵, "原本の印": p["印"], "答えの原文": 回答, "受付番号": p["receipt"], "回答日": 回答日,
                 **({"効く月": 月} if 月 else {}), **({"訂正する番号": str(訂正)} if 訂正 else {}),
                 **({"年度": 年度} if 年度 else {})}
            この送信.append(x)
        if 再送:
            知らせ.append(f"受付 {p['receipt']} はもう 質問と回答 に入っている＝" +
                       ("原本は重ねず、答えの行の無い問いだけ窓へ渡す" if この送信 else "何も渡さない"))
            for x in この送信:
                if リンク := 送信のリンク.get(p["印"]) or 送信のリンク.get(p["receipt"]):
                    x["原本のリンク"] = リンク
        原本だけ += この送信
    if 赤:
        return {**空, "知らせ": 知らせ, "赤": 赤}
    return {"受付たち": 受付たち, "原本たち": 原本たち, "原本だけ": 原本だけ,
            "全体の補足": "\n".join(全体), "知らせ": 知らせ, "赤": []}


def 答えを渡す(貼り戻しの返し: dict, 原本を受ける) -> dict:
    """`貼り戻し` の返し → 原本を受ける（原本 1 つにつき 1 回・返すのはリンク）を呼び、原本だけ の答えに 原本のリンク を付ける。
    口は呼ぶ側が渡す（`答えの表.原本を受ける(名, 本文) -> リンク`）。→ {リンク: {印: リンク}, 原本だけ, 赤}。
    値にして書くのは窓の LLM（月次/口.py の 答えを書く＝証拠の行も同じ 1 本）。"""
    if 貼り戻しの返し.get("赤"):
        return {"リンク": {}, "原本だけ": [], "赤": list(貼り戻しの返し["赤"])}
    リンク, 赤, 原本だけ = {}, [], []
    for o in 貼り戻しの返し.get("原本たち", []):
        リンク[o["印"]] = 原本を受ける(o["名"], o["本文"])
    for x in 貼り戻しの返し.get("原本だけ", []):
        l = x.get("原本のリンク") or リンク.get(x["原本の印"])
        if not l:
            赤.append(f"問い {x['問いの鍵']}: 原本 {x['原本の印']} のリンクが無い（原本を受ける を先に呼ぶ）")
            continue
        原本だけ.append({**x, "原本のリンク": l})
    return {"リンク": リンク, "原本だけ": 原本だけ, "赤": 赤}


def _状況(役: str) -> str:
    """管理表「確認ページ」の 状況 の字（ページ 1 枚ごとの配りの記録）。問いの状態（まだ聞いていない・聞いている・答えた・取り下げ）は
    この列で決めない＝1_問い の 取り下げ の列の印・リンク・網の埋まりから `種.状態` が出す（状態は列に持たない）。"""
    return _表.値の字("確認ページ", "状況", 役)


def 管理表の行(会社の一覧: list, 会社: str, 支給月: str | None, 用: str, 何のための質問か: str, 問いの数: int, URL: str,
             載せた日: str, 支給の月=None, *, 実送付日時: str = "", 実送付根拠: str = "",
             ページ版: str = "", 問いの鍵=None) -> dict:
    """管理表「確認ページ」タブの 1 行（管理表/ の書く口の 行たち に渡す形）。支給年月は 6 桁の YYYYMM（支給月が None＝全社の決まりなら空）。
    会社の一覧: 管理表「会社」の今の値（get_values のまま）。会社（顧客ID か呼び名）の顧客ID をここから引く
    （振らない）。引けない（一覧に無い・同じ呼び名が 2 行）時は行を作らずに拒む（口は終わりの値 2）。"""
    if 用 not in 用たち:
        raise ValueError(f"用 {用!r} は {'・'.join(用たち)} のどれか")
    c = 会社を引く(会社の一覧, 会社)
    証拠 = {k: "" for k in ("実送付日時", "実送付根拠", "ページ版", "問いの鍵", "実送付版", "実送付問いの鍵")}
    if 実送付日時 or 実送付根拠:
        from datetime import datetime
        if not (実送付日時 and 実送付根拠 and ページ版 and isinstance(問いの鍵, list)):
            raise _表.拒む("確認ページ: 実送付日時・実送付根拠・ページ版・問いの鍵の並びをそろえる")
        try:
            d = datetime.fromisoformat(実送付日時)
            if d.tzinfo is None:
                raise ValueError("時差が無い")
        except ValueError as e:
            raise _表.拒む("確認ページ: 実送付日時は時差つき日時で渡す") from e
        keys = [str(k).strip() for k in 問いの鍵]
        if any(not k for k in keys) or len(set(keys)) != len(keys) or len(keys) != int(問いの数):
            raise _表.拒む("確認ページ: 問いの鍵は空・重複がなく、問いの数と一致する並びで渡す")
        証拠 = {"実送付日時": 実送付日時, "実送付根拠": 実送付根拠, "ページ版": ページ版,
              "問いの鍵": json.dumps(keys, ensure_ascii=False), "実送付版": ページ版,
              "実送付問いの鍵": json.dumps(keys, ensure_ascii=False)}
    elif ページ版 or 問いの鍵 is not None:
        if not ページ版 or not isinstance(問いの鍵, list):
            raise _表.拒む("確認ページ: 現在のページ版と問いの鍵の並びをそろえる")
        keys = [str(k).strip() for k in 問いの鍵]
        if any(not k for k in keys) or len(set(keys)) != len(keys) or len(keys) != int(問いの数):
            raise _表.拒む("確認ページ: 問いの鍵は空・重複がなく、問いの数と一致する並びで渡す")
        証拠.update({"ページ版": ページ版, "問いの鍵": json.dumps(keys, ensure_ascii=False)})
    return {
        "顧客ID": c["顧客ID"], "載せた日": 載せた日, "会社": c["会社"],
        "支給年月": 支給月の字.字にする(*支給月の字.読む(支給月の名(支給月, 支給の月)), "年月") if 支給月 else "",
        "何の確認か": 用, "何のための質問か": 何のための質問か, "問いの数": 問いの数,
        "確認ページ": URL, "答えていただいた日": "", "答えた方": "", "状況": _状況("待ち"), **証拠,
    }


def _鍵の列(前の行: dict) -> dict:
    """管理表で読んだ前の行（`管理表.行の辞書` の 1 行）から、行を探す鍵（顧客ID・載せた日・確認ページ）を取る。
    顧客ID の空い行は拒む（呼び名で探さない＝呼び名を変えた会社の行を別の行と読まない）。会社 は写さない
    （見せるだけの列＝管理表.書く が会社の一覧の今の名を書く。前の行の古い呼び名を渡すと取り違えと読まれて拒まれる）。"""
    if not str(前の行.get("顧客ID") or "").strip():
        raise _表.拒む("確認ページ: 前の行に 顧客ID が無い（管理表の行を 顧客ID の列ごと読んで渡す・呼び名では探さない）")
    return {"顧客ID": str(前の行["顧客ID"]).strip(), "載せた日": 前の行["載せた日"],
            "確認ページ": 前の行["確認ページ"]}


def 差し替えの行(前の行: dict) -> dict:
    """配り直した時、前の行の状況を 差し替え にする（鍵の列と書く列だけ）。ページ 1 枚の記録で、問いを下げる・戻すはこの字で決めない
    （問いの取り下げは 1_問い の 取り下げ の列・`種.状態`）。"""
    return {**_鍵の列(前の行), "状況": _状況("差し替え")}


def 取り下げの行(前の行: dict) -> dict:
    """配った確認ページの問いを全部下げた時、その行の状況を 取り下げ にする（鍵の列と書く列だけ）。下げた事の記録で、
    問いを下げるのは 1_問い の 取り下げ の列（`質問と回答.取り下げる`）＝この字から問いの状態を読まない。"""
    return {**_鍵の列(前の行), "状況": _状況("取り下げ")}


def 戻しの行(前の行: dict) -> dict:
    """取り下げた問いを戻した時、取り下げ にした行の状況を 待ち へ戻す（鍵の列と書く列だけ）＝そのページの配りの記録を戻す。
    問いが戻ったかはこの字で決めない（1_問い の 取り下げ の列が空か＝`種.状態`）。"""
    return {**_鍵の列(前の行), "状況": _状況("待ち")}


def お答えの行(前の行: dict, 答えていただいた日: str, 答えた方: str) -> dict:
    """ページの答えを受け取った時の行（状況＝答えた・ページ 1 枚ごと）。問いの 答えた（網が全部埋まった）とは別＝`種.状態` が決める。"""
    return {**_鍵の列(前の行), "答えていただいた日": 答えていただいた日, "答えた方": 答えた方, "状況": _状況("答えた")}


# ── 呼び口 ────────────────────────────────────────────────
口たち = ("作る", "検査", "貼り戻し", "出し直す", "新しい問いを書く", "管理表の行", "土台の検査")


def _口(名: str, 入力: dict):
    if 名 == "作る":
        return 作る(入力)
    if 名 == "検査":
        return {"赤": 問いの検査(入力["問い"], (入力.get("内部の言葉") or ()))}
    if 名 == "貼り戻し":
        return 貼り戻し(入力["格子たち"], 入力["問い"], 入力["答え"], 入力["回答日"], 入力.get("版"),
                    受領情報=入力.get("受領情報"), 原本の本文たち=入力.get("原本の本文たち"))   # 版を省くと赤
    if 名 == "出し直す":   # 入力: {表: 質問と回答の格子たち, 顧客ID, 新しい問い: [問いの行], 出し直す: [設問.まとめる の 出し直す の鍵], 内部の言葉?, 今日?}
        try:
            return 出し直しと新しい問い(qa.読む(入力["表"]), 入力["顧客ID"], 入力.get("新しい問い"), 入力.get("出し直す") or (),
                                    入力.get("内部の言葉") or (), 入力.get("今日", ""))
        except ValueError as e:   # 鍵の重なり・下げるのに今日が無い＝名指しして止める（終わりの値 2）
            return {"赤": [str(e)]}
    if 名 == "新しい問いを書く":   # 入力: {表, 顧客ID, 新しい問い: [出し直す の 新しい鍵 の問いの行], 聞いた支給月, 聞いた日, 内部の言葉?}
        if "月ごと" in 入力:
            return {"赤": ["月ごと は渡さない（毎月聞く問いかは 問いの行＝設問が返した行 の列 月ごと だけが決める）"]}
        try:
            return 新しい問いを書く(qa.読む(入力["表"]), 入力["顧客ID"], 入力.get("新しい問い") or [], 入力["聞いた支給月"],
                             入力["聞いた日"], (入力.get("内部の言葉") or ()))
        except ValueError as e:   # 決まりの外の問い＝名指しして 1 つも書かず止める（終わりの値 2）
            return {"赤": [str(e)]}
    if 名 == "管理表の行":
        try:
            return 管理表の行(**入力)
        except _表.拒む as e:   # 顧客ID が引けない＝行を返さず赤（終わりの値 2）
            return {"赤": [str(e)]}
    if 名 == "土台の検査":   # 入力: {file: 確認ページの path, 表: 前の答えの表を置く.py の標準出力（か、それを書いた file の path）}
        try:
            return 土台の検査(入力.get("file", ""), 入力.get("表"))
        except ValueError as e:   # 表・file が無い・check.mjs が照らせない＝赤（終わりの値 2）
            return {"赤": [str(e)]}
    raise 口の引数.知らない口(f"知らない口: {名!r}（{'・'.join(口たち)} のどれか）")


def main(引数: list[str]) -> int:
    """CLI の口。名は関数の中に置く（モジュールの頭で 名 を置くと、口が呼ぶ関数 名() を隠して動かない）。"""
    口の字 = 口の引数.口の名(引数, 口たち, f"使い方: python3 確認ページ/確認ページ.py <{'|'.join(口たち)}> < 入力.json")
    try:
        out = _口(口の字, json.load(sys.stdin))
    except 口の引数.知らない口 as e:
        口の引数.使い方を誤った(str(e))
    json.dump(out, sys.stdout, ensure_ascii=False, indent=1)
    print()
    return 2 if isinstance(out, dict) and out.get("赤") else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
