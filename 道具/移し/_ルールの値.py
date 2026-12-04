"""移しの部品の共通: ルールの値の字のそろえと、照らす値かの除き（移す側 ルールのタブ.py と照らす側 道具/答えとマスタの照らし.値を分ける が同じ 値の字 を呼ぶ）。
  - 値の字: 項目の表（芯/設定の表.json）の選べる値と揺れで表の字に寄せる。端数の語は 芯/計算/形.語をそろえる（切り上げ＝切上げ）。
    寄らない字はそのまま（意味の違う値を同じにしない）。
  - 適用開始の字: 支給月の字（2026-06・2026.06支給 など）を 1 つの字にそろえる。読めない字はそのまま。
  - 照らす値か: 項目.json に在る項目で、値が空でない（空の行・知らない項目は移さない＝照らさない）。
"""
from __future__ import annotations

from 初期設定 import 型の口
from 芯 import 支給月の字, 設定


def _字(v) -> str:
    return "" if v is None else str(v).strip()


def 値の字(項目: str, v) -> str:
    s = 設定.揃える(v)
    e = 設定.表().get(項目) or {}
    if e.get("形") == "端数の語":
        from 芯.計算.形 import 語をそろえる
        s = 語をそろえる(s)
    if e.get("選べる値") or e.get("揺れ"):
        当たり = 設定._選ぶ(e, s)
        if 当たり is not None:
            return 設定.揃える(当たり)
    return s


def 適用開始の字(v) -> str:
    s = _字(v)
    年月 = 支給月の字.読む(s) if s else None
    return 支給月の字.字にする(*年月, 形="殻") if 年月 else 設定.揃える(s)


def 照らす値か(項目: str, v) -> bool:
    return bool(_字(v)) and 項目 in {x["項目"] for x in 型の口.項目たち()}
