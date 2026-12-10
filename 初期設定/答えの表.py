"""答えの表: 質問と回答 の 1_問い と 2_マスタ の 11_調べの記録 の 方法＝答え の行を読み、計算で出す値（開いた問い・止まる人）を出す 1 か所。

正本は docs/設計/答えの表.md。人の答えは 2_答え でなく 11_調べの記録 の 1 行（方法＝答え・出所.場所＝問いの鍵・出所.資料＝答えの原本への
リンク・出所.原文＝答えの原文・日付＝回答日・資料の版＝受付番号）＝ほかの調べた値と同じ 13 列の行（入口/調べの記録.py・芯/調べの記録.py）。
人・項目・月の値を決めるのはマスタと確定した勤怠だけ（答えは 月次/台帳へ書く.答えを書く手順 がそこへ書く・11 は証拠の記録・ここは値を決めない）。列に持たない値（状態・仕事）は
ここで毎回出す（§0 決まり 1）。
本 = {タブの名: 格子} … 質問と回答.読む・呼ぶ が 入力["表"] で受けるのと同じ形:
- 1_問い（か役の名 問い）: 格子は見出しの行＋値の行の list の list（行は {見出し: 値} の dict でもよい）
- 11_調べの記録（か役の名 調べの記録）: タブの行（列の名の dict か格子）か、芯の行（「出所」を持つ dict）の並び
- 答えの原本: 本["答えの原本"] = [{"リンク": …, "問いの鍵": …, "顧客ID": …}]（Drive の答えの原本の 1 ファイルごと）
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ここ = Path(__file__).resolve().parent
if str(ここ.parent) not in sys.path:
    sys.path.insert(0, str(ここ.parent))

from 初期設定 import 型の口 as 口  # noqa: E402
from 入口 import 調べの記録 as 記録  # noqa: E402
from 芯 import 調べの記録 as 芯の記録  # noqa: E402
from 芯.字 import 会社の照らし字, 同じ会社か  # noqa: E402

シート = "質問と回答"
問いのタブ = ("1_問い", "問い")
記録のタブ = ("11_調べの記録", "調べの記録")   # 2_マスタ の本 マスタの変更の記録 のタブ（答えはここの 方法＝答え の行）
原本の鍵 = "答えの原本"
答えの方法 = "答え"

# 列の名と並びの正本は型（初期設定/型.json の 質問と回答 の 1_問い の「列」）＝ここに写さない
問いの列 = tuple(c["名"] for c in 口.列(口.名("質問と回答"), "問い"))

全体 = "会社"   # 対象 の 会社（その会社の全員）
社員の書き先 = "マスタ/社員"   # 社員の列（書ける列の正本は 芯.設定.書ける列）を ただの値 として マスタ/社員 のその人の行に書く


# --- 読む ---------------------------------------------------------------------------------------------------------

def _字(v) -> str:
    return "" if v is None else str(v)


def _格子(本: dict, 名たち) -> list:
    for 名 in 名たち:
        if 名 in (本 or {}):
            return (本 or {})[名] or []
    return []


def _行たち(格子, 列たち=None) -> list[dict]:
    """格子 → [{見出し: 値}]。見出しの行は 列たち の名が 1 つでも在る最初の行（無ければ 1 行目）。空の行は飛ばす。"""
    if not 格子:
        return []
    if all(isinstance(r, dict) for r in 格子):
        return [{k: _字(v).strip() for k, v in r.items()} for r in 格子 if any(_字(v).strip() for v in r.values())]
    名たち = set(列たち or ())
    h = next((i for i, r in enumerate(格子) if 名たち & {_字(c).strip() for c in (r or [])}), 0)
    頭 = [_字(c).strip() for c in 格子[h]]
    out = []
    for r in 格子[h + 1:]:
        r = [r.get(c, "") for c in 頭] if isinstance(r, dict) else list(r or [])
        if not any(_字(c).strip() for c in r):
            continue
        out.append({c: (_字(r[i]).strip() if i < len(r) else "") for i, c in enumerate(頭) if c})
    return out


def _そろえる(行: dict, 列たち) -> dict:
    return {c: _字(行.get(c)).strip() for c in 列たち}


def 会社の本(本, 顧客ID: str) -> dict:
    """本を 1 社の本に絞った写し: 1_問い・答えの原本 の行のうち 顧客ID がこの会社か空の行と、調べの記録 の 会社 がこの会社の行だけ。

    質問と回答は事務所に 1 冊で何社もの行が入る。止まる人・開いている問い は渡された本の全部の行を見るので、
    会社ごとの止まりはこれで絞った本で出す（ほかの会社の開いた問いでこの会社を止めない）。顧客ID が空なら止める。"""
    if not 会社の照らし字(顧客ID):
        raise ValueError("会社の本: 顧客ID が空（どの会社の行か絞れない）")

    def この会社(r: dict) -> bool:
        return 同じ会社か(r.get("顧客ID"), 顧客ID, 空も=True)

    out = dict(本 or {})
    名 = next((n for n in 問いのタブ if n in out), None)
    if 名 is not None:
        out[名] = [dict(r) for r in _行たち(out[名], 問いの列) if この会社(r)]
    名 = next((n for n in 記録のタブ if n in out), None)
    if 名 is not None:
        out[名] = [r for r in 記録の行を読む(本) if 同じ会社か(r.get("会社"), 顧客ID)]
    if 原本の鍵 in out:
        out[原本の鍵] = [f for f in out[原本の鍵] or () if この会社(f)]
    return out


def 問いの行を読む(本) -> list[dict]:
    """1_問い の行（列の名は §1 のまま・無い列は空の字）。"""
    return [_そろえる(r, 問いの列) for r in _行たち(_格子(本, 問いのタブ), 問いの列)]


def 記録の行を読む(本) -> list[dict]:
    """調べの記録 の行（Drive の見出し）→ 芯の行（入口/調べの記録.タブを読む と同じ形）。芯の行（出所 を持つ dict）で渡されればそのまま。"""
    格子 = _格子(本, 記録のタブ)
    if 格子 and all(isinstance(r, dict) and "出所" in r for r in 格子):
        return list(格子)
    return 記録.タブを読む(_行たち(格子, 記録.見出し()))


def 答えの行を読む(本) -> list[dict]:
    """調べの記録 の 方法＝答え の行（芯の行）。問いの鍵は 出所.場所・答えの原本へのリンクは 出所.資料。"""
    return [r for r in 記録の行を読む(本) if r.get("方法") == 答えの方法]


def 答えの鍵(行: dict) -> str:
    """答えの行（芯の行）の問いの鍵＝出所.場所。"""
    return _字((行.get("出所") or {}).get("場所")).strip()


def 答えの原本(行: dict) -> str:
    """答えの行（芯の行）の答えの原本へのリンク＝出所.資料。"""
    return _字((行.get("出所") or {}).get("資料")).strip()


def 月の形(v) -> str:
    v = _字(v).strip()
    return (口.支給月の字.そろえる(v, "中") or v) if v else ""


def _確認範囲(q: dict) -> list[dict]:
    v = _字(q.get("確認範囲")).strip()
    if not v:
        return []
    try:
        xs = json.loads(v)
    except ValueError:
        raise ValueError(f"問い {q.get('問いの鍵')} の 確認範囲 が JSON と読めない") from None
    if not isinstance(xs, list) or not all(isinstance(x, dict) for x in xs):
        raise ValueError(f"問い {q.get('問いの鍵')} の 確認範囲 は JSON の配列で持つ")
    return xs


def _範囲の対象(s: dict) -> str:
    段 = _字(s.get("段")).strip()
    対 = _字(s.get("対象")).strip()
    return 全体 if 段 == 全体 or 対 in ("", 全体) else 対


def _答えの対象(a: dict) -> str:
    """答えの行（芯の行）の対象: 段＝会社 は 会社・ほかは 対象（人は社員の NO・勤務の型は型の名）。"""
    return 全体 if a.get("段") == 全体 or not _字(a.get("対象")).strip() else _字(a.get("対象")).strip()


def _範囲が月に当たる(s: dict, 支給月: str) -> bool:
    """確認範囲の 1 つがその支給月に当たるか（単位 支給月 は 開始〜終了・継続 は 開始 以後・日付・年度 は当たるとみなす＝止める側に倒す）。"""
    if not 支給月:
        return True
    適用 = s.get("適用") or {}
    単位 = _字(適用.get("単位")).strip()
    始, 終 = 月の形(適用.get("開始"))[:7], 月の形(適用.get("終了"))[:7]
    if 単位 == "支給月":
        return (not 始 or 始 <= 支給月) and (not 終 or 支給月 <= 終)
    if 単位 == "継続":
        return not 始 or 始[:7] <= 支給月
    return True


# --- 計算で出す値（§2） --------------------------------------------------------------------------------------------

def 有給だけか(書き先, 何を) -> bool:
    """マスタ/社員 の 有給の始め の列だけに効く候補の行（給与の値を変えない・止めるのは有給だけ）。"""
    return _字(書き先).strip() == 社員の書き先 and _字(何を).strip().startswith("有給の始め")


def _問いの候補の行(q: dict) -> list[dict]:
    try:
        前 = json.loads(q.get("前提") or "{}")
    except ValueError:
        return []
    候補 = 前.get("振り分けの候補") if isinstance(前, dict) else None
    if not isinstance(候補, dict):
        return []
    return [r for rs in 候補.values() if isinstance(rs, list) for r in rs if isinstance(r, dict)]


def 問いの仕事(q: dict) -> str:
    """問いの 仕事（締め／計算）＝前提の振り分けの候補の 何を の項目の 仕事（項目.json・正本は 型の口.項目の仕事）が全部同じ 1 つの時だけそれ。
    候補が無い・項目でない名（日の答えの `日付.列` など）・仕事が割れる時は ''＝決まらない（止まる人 は締めでも計算でも止める＝止める側に倒す）。"""
    仕事 = {口.項目の仕事(_字(r.get("何を")).strip()) for r in _問いの候補の行(q)}
    return next(iter(仕事)) if len(仕事) == 1 and next(iter(仕事)) in 口.仕事たち() else ""


def 開いている問い(本, 支給月: str = "") -> list[dict]:
    """取り下げでなく、確認範囲の対象のうち答えの行（調べの記録 の 方法＝答え・出所.場所＝問いの鍵）が無い物が残る問い（1_問い の行の dict）。
    毎月 の問いは 聞いた支給月 がその支給月の物だけ。確認範囲の空い問いは、その鍵の答えの行が 1 つも無ければ開いている。"""
    月 = 月の形(支給月)
    答え = 答えの行を読む(本)
    out = []
    for q in 問いの行を読む(本):
        if q["取り下げ"]:
            continue
        if 月 and q["月ごと"] == "毎月" and 月の形(q["聞いた支給月"]) not in ("", 月):
            continue
        if _残る対象(q, 答え, 月):
            out.append(q)
    return out


def _残る対象(q: dict, 答え: list[dict], 月: str = "") -> list[str]:
    """問いの確認範囲の対象のうち、答えの行の無い対象（会社 か 社員の NO・勤務の型の段は型の名）。"""
    鍵 = q["問いの鍵"]
    行 = [a for a in 答え if 答えの鍵(a) == 鍵
         and (not 会社の照らし字(q["顧客ID"]) or 同じ会社か(a.get("会社"), q["顧客ID"], 空も=True))]
    範囲 = [s for s in _確認範囲(q) if _範囲が月に当たる(s, 月)]
    if not 範囲:
        return [] if 行 or _確認範囲(q) else [全体]
    答えた = {_答えの対象(a) for a in 行}
    out = []
    for s in 範囲:
        対 = _範囲の対象(s)
        if _字(s.get("段")).strip() == "勤務の型":
            if not 行 and 対 not in out:
                out.append(対)
        elif 対 not in 答えた and 対 not in out:
            out.append(対)
    return out


def 原本だけの問い(本) -> list[dict]:
    """答えの原本は在るのに、調べの記録 にその原本（か その問い）の答えの行が無い物（§0 決まり 3）。
    本["答えの原本"] の 1 ファイルごとに {問いの鍵, 顧客ID, リンク, 確認範囲} を返す（問いの鍵 の無い原本は問いの鍵・確認範囲 が空）。"""
    答え = 答えの行を読む(本)
    書いた原本 = {答えの原本(a) for a in 答え} - {""}
    書いた鍵 = {答えの鍵(a) for a in 答え} - {""}
    問い = {q["問いの鍵"]: q for q in 問いの行を読む(本)}
    out = []
    for f in _行たち(本.get(原本の鍵) if isinstance(本, dict) else None, ("リンク", "問いの鍵")):
        リンク, 鍵 = _字(f.get("リンク")).strip(), _字(f.get("問いの鍵")).strip()
        if not リンク or リンク in 書いた原本 or (鍵 and 鍵 in 書いた鍵):
            continue
        q = 問い.get(鍵) or {}
        if q.get("取り下げ"):
            continue
        out.append({"問いの鍵": 鍵, "顧客ID": _字(f.get("顧客ID")).strip() or q.get("顧客ID", ""), "リンク": リンク,
                    "確認範囲": q.get("確認範囲", "")})
    return out


def 止まる人(本, 支給月: str = "") -> dict[str, list[dict]]:
    """対象（社員の NO・会社の問いは `会社`＝その会社の全員）→ 止める訳の並び。訳は {問いの鍵, 項目, 有給だけ, 仕事, 何が}。
    項目＝止まる値の 何を（分からなければ空）・有給だけ＝マスタ/社員 の 有給の始め の列だけに効く（給与は止めない）。
    仕事＝その問いの仕事（`問いの仕事`・締め／計算・決まらなければ空＝締めでも計算でも止める）。締めは 仕事＝計算 の訳で止めず、
    計算は 仕事＝締め の訳で止めない（止める人を選ぶのは 月次 の 人ごとの止まり）。
    顧客ID ごとに分けたい時は 会社の本 で絞って渡す。
    開いている問いの確認範囲の対象・原本はあるのに答えの行が無い問いの対象（§2）。答えの値はマスタと確定した勤怠へ
    書いてから効く（月次/台帳へ書く.答えを書く手順・値の足りない人は締めと計算の止めで止まる）。"""
    月 = 月の形(支給月)
    out: dict[str, list[dict]] = {}

    def 足す(誰: str, 鍵: str, 項目: str, 有給: bool, 仕事: str, 何が: str) -> None:
        誰 = 誰 or 全体
        訳 = {"問いの鍵": 鍵, "項目": 項目, "有給だけ": bool(有給) and 誰 != 全体, "仕事": 仕事, "何が": 何が}
        if 訳 not in out.setdefault(誰, []):
            out[誰].append(訳)

    答え = 答えの行を読む(本)
    for q in 開いている問い(本, 月):
        候補 = _問いの候補の行(q)
        項目たち = {_字(r.get("何を")).strip() for r in 候補} - {""}
        有給 = bool(候補) and all(有給だけか(r.get("書き先") or r.get("反映先"), r.get("何を")) for r in 候補)
        for 対 in _残る対象(q, 答え, 月):
            足す(対, q["問いの鍵"], next(iter(項目たち)) if len(項目たち) == 1 else "", 有給, 問いの仕事(q),
                f"問い {q['問いの鍵']} の答えがまだ無い（{q['問いの文'][:40]}）")
    問いたち = {q["問いの鍵"]: q for q in 問いの行を読む(本)}
    for x in 原本だけの問い(本):
        対象たち = [_範囲の対象(s) for s in _確認範囲(x)] or [全体]
        仕事 = 問いの仕事(問いたち[x["問いの鍵"]]) if x["問いの鍵"] in 問いたち else ""
        for 対 in 対象たち:
            足す(対, x["問いの鍵"], "", False, 仕事,
                f"答えの原本 {x['リンク']} は在るのに 調べの記録 に答えの行が無い（問い {x['問いの鍵'] or '無し'}）")
    return out
