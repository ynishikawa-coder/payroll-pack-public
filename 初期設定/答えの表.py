"""答えの表: 質問と回答 の 1_問い と 2_マスタ の 11_調べの記録 の 方法＝答え の行を読む 1 か所（値も答え済みも決めない）。

正本は docs/設計/答えの表.md。人の答えは 2_答え でなく 11_調べの記録 の 1 行（方法＝答え・出所.場所＝問いの鍵・出所.資料＝答えの原本への
リンク・出所.原文＝答えの原文・日付＝回答日・資料の版＝受付番号）＝ほかの調べた値と同じ 13 列の行（入口/調べの記録.py・芯/調べの記録.py）。
人・項目・月の値を決めるのはマスタと確定した勤怠だけ（答えは LLM が 月次/流し込む.py でそこへ書く・11 は証拠の記録・ここは値を決めない）。
本 = {タブの名: 格子} … 質問と回答.読む・呼ぶ が 入力["表"] で受けるのと同じ形:
- 1_問い（か役の名 問い）: 格子は見出しの行＋値の行の list の list（行は {見出し: 値} の dict でもよい）
- 11_調べの記録（か役の名 調べの記録）: タブの行（列の名の dict か格子）か、芯の行（「出所」を持つ dict）の並び
"""
from __future__ import annotations

import sys
from pathlib import Path

ここ = Path(__file__).resolve().parent
if str(ここ.parent) not in sys.path:
    sys.path.insert(0, str(ここ.parent))

from drive口 import 見出しの幅に揃える  # noqa: E402  (読む格子の形の正本)
from 初期設定 import 型の口 as 口  # noqa: E402
from 入口 import 調べの記録 as 記録  # noqa: E402
from 芯.字 import 字にする as _字  # noqa: E402

シート = "質問と回答"
問いのタブ = ("1_問い", "問い")
記録のタブ = ("11_調べの記録", "調べの記録")   # 2_マスタ の本 マスタの変更の記録 のタブ（答えはここの 方法＝答え の行）
答えの方法 = "答え"

# 列の名と並びの正本は型（初期設定/型.json の 質問と回答 の 1_問い の「列」）＝ここに写さない
問いの列 = tuple(c["名"] for c in 口.列(口.名("質問と回答"), "問い"))

全体 = "会社"   # 対象 の 会社（その会社の全員）
社員の書き先 = "マスタ/社員"   # 社員の列（書ける列の正本は 芯.設定.書ける列）を ただの値 として マスタ/社員 のその人の行に書く


# --- 読む ---------------------------------------------------------------------------------------------------------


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
        r = [r.get(c, "") for c in 頭] if isinstance(r, dict) else 見出しの幅に揃える([頭, list(r or [])])[1]   # 読む格子の形の正本
        if not any(_字(c).strip() for c in r):
            continue
        out.append({c: _字(v).strip() for c, v in zip(頭, r) if c})
    return out


def _そろえる(行: dict, 列たち) -> dict:
    return {c: _字(行.get(c)).strip() for c in 列たち}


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


日の答えの鍵の列 = ("会社", "支給月", "NO", "日付")   # 確定した勤怠の 1 日を指す列＝答えの 対象・効く月 が持つ（答えの 項目 にしない）


def 日の答えか(効く月) -> bool:
    """答えの行が日の答え（確定した勤怠の 1 人の 1 日の 1 列を決める答え）か＝効く月が YYYY-MM-DD。マスタの答えは
    YYYY-MM か空。日の答えとマスタの答えの分け方の正本はここ 1 つ（組む 質問と回答.答えの行を組む が読む）。"""
    import re
    return bool(re.fullmatch(r"\d{4}-\d{2}-\d{2}", _字(効く月).strip()))


def 日の答えの列たち() -> tuple[str, ...]:
    """日の答えの 項目 にできる名＝確定した勤怠の列（型.json の正本）から日を指す列を除いた物（項目.json の項目でない）。"""
    return tuple(h for h in 口.見出し(口.名("台帳"), "確定した勤怠") if h not in 日の答えの鍵の列)


# --- 計算で出す値（§2） --------------------------------------------------------------------------------------------
