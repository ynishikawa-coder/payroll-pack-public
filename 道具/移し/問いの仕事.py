"""移しの部品「問いの仕事」（W12）: 質問と回答 1_問い に列 仕事（締め／計算＝その問いがどちらの仕事を止めるか）を足す案を出す
（docs/設計/締めと計算.md §8）。
  - 1_問い に行が在って 仕事 の列が無い → 見出しの右の端の次へ列の名を書く（値は空のまま）。
  - 仕事 の空の行 → 問う物（どちらの仕事の問いかは推さない）。
足した後は列が在る＝もう一度点検しても書く案は出ない。出す字に人の名・値・id を入れない（タブ・行だけ）。
"""
from __future__ import annotations

import sys
from pathlib import Path

根 = Path(__file__).resolve().parents[2]
for p in (根,):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))

from 初期設定 import 型の口  # noqa: E402
from 道具.移し import _新しい形 as 形  # noqa: E402
from 芯 import 字 as 芯の字  # noqa: E402


def 照らす(場) -> None:
    r, 点 = 場.結果, 場.点
    事務所 = 点.事務所
    シート = 型の口.名("質問と回答")
    本 = 型の口.タブの本(シート, "問い")
    if 本 not in 場.物:
        return
    sid = 場.物[本]
    D = 型の口.タブの名(シート, "問い")
    if D not in 場.口.タブを並べる(sid):
        return
    格子 = 場.口.表を読む(sid, f"'{D}'!A1:ZZ")
    h, 行 = 点._行たち(格子)
    if not 行:
        return
    列 = 形.問いの仕事の列
    鍵 = 型の口.顧客IDの列()
    if 列 not in h:
        n = len(h)
        while n and not h[n - 1]:
            n -= 1
        セル = f"{芯の字.列の字(n + 1)}1"
        r.誤り(事務所, "問いの仕事の列が無い", D)
        r.案(事務所, "書く物", {"本": 本, "タブ": D, "セル": セル, "列": 列, "前": "", "値": 列,
                              "訳": "問いがどちらの仕事（締め／計算）を止めるか"},
             点._セルの当て(sid, D, セル, 格子))
    for x in 行:
        if not str(x.get(列, "") or "").strip() and str(x.get("状態", "") or "").strip() != 型の口.済の字():
            c = x.get(鍵, "") or 事務所
            r.案(c, "問う物", {"本": 本, "タブ": D, "行": x["_行"], "列": 列, "問い": "この問いは締めと計算のどちらを止めるか（締め／計算）"})
