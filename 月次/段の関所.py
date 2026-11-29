#!/usr/bin/env python3
"""段の関所 — 毎月の流れの各段（0 初期設定・1 材料をそろえる・2 給与計算・3 突き合わせと納品）の入口と終わりの 1 か所。

各段の終わりに管理表「段」（7_段）へ今の段を書き、書いていない段の次へは進めない。関所の決まりはここだけが持ち、
書く命令（出口/出す.py・月次/書く手順を当てる.py --支給月）は書く前に `入る` を呼ぶ（決まりは写さない）。

使い方:
  python3 月次/段の関所.py 入る   --段 <0|1|2|3> --会社 <会社> --支給月 <YYYY-MM> --回 <給与|賞与> [--根 <id>] [--鍵の変数名 …]
  python3 月次/段の関所.py 終える --段 <0|1|2|3> --会社 <会社> --支給月 <YYYY-MM> --回 <給与|賞与> [--根 <id>] [--鍵の変数名 …]

- 入る: 7_段 のその会社（顧客ID）×支給月×回の行を読む。段 1 から先は、行が無い時は「前の段を 7_段 に書いてから」、
  行の段がまだ前の段の時は「前の段が済んでいない」と言って止める（何もしない・書かない）。段 0 は前の段が無いので通る。
- 終える: 入ると同じ関所を通ってから、出口/段を見る.py と同じ手順（出す の試し＝書かない）で今の段を見て、7_段 へ 1 行を書く
  （同じ顧客ID×支給月×回の行は上書き）。試しの月（出す物を書かない月）でも書く。書くのは 7_段 の 1 行だけ
  （出す物・ほかの管理表のタブ・台帳には書かない）。段の分けの正本は 管理表/段.py、書く行の形は 出口/段を見る.書く。
- 根の id は --根 か環境の変数 PAYROLL_OFFICE_ROOT_ID。鍵は環境の変数の名で受ける（値は受けない・出さない）。
exit: 0＝通った（終える は書いた）／2＝止めた（関所で止めた・見られない・書けない。訳は stdout の JSON の 赤）。
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from datetime import date
from pathlib import Path

根の場所 = Path(__file__).resolve().parents[1]
if str(根の場所) not in sys.path:
    sys.path.insert(0, str(根の場所))

import drive口  # noqa: E402
from 出口 import 出す as 出  # noqa: E402
from 出口 import 段を見る as 見る  # noqa: E402
from 管理表 import 段 as 段の口  # noqa: E402

毎月の段 = 段の口.段たち[:4]   # 関所を持つ段（済み は段でなく終わり）
_順 = {段: i for i, 段 in enumerate(段の口.段たち)}
前の段を書いてから = "前の段を 7_段 に書いてから"
前の段が済んでいない = "前の段が済んでいない"


class 止めた(Exception):
    """関所で止めた（訳は文のまま返す）。"""


def 段の名(段) -> str:
    """0〜3 か段の名 → 段の名（段.py の 段たち の字）。"""
    s = str(段).strip()
    for 名 in 毎月の段:
        if s in (名, 名[:1]):
            return 名
    raise 止めた(f"形: 段は {'・'.join(x[:1] for x in 毎月の段)} のどれか（{s!r}）")


def 段の行を読む(口, 会社の置き場: dict, 支給月: str, 回: str) -> dict | None:
    """7_段 のその会社（顧客ID）×支給月×回の行（無ければ None）。引き方の正本は 出口/段を見る.py の 段を読む（ここで引かない）。"""
    return 見る.段を読む(口, 会社の置き場, 支給月, 回)


def 入る(口, 会社の置き場: dict, 支給月: str, 回: str, 段) -> dict | None:
    """段の入口の関所。段 1 から先は 7_段 の行が前の段より先へ進んでいないと 止めた。返り: 読んだ 7_段 の行。"""
    名 = 段の名(段)
    if 名 == 毎月の段[0]:
        return 段の行を読む(口, 会社の置き場, 支給月, 回) if 会社の置き場.get(出._管理表の鍵()) else None
    前 = 段の口.段たち[_順[名] - 1]
    行 = 段の行を読む(口, 会社の置き場, 支給月, 回)
    対象 = f"{会社の置き場.get('会社', '')}・{支給月}・{出.回の名.get(回, 回)}"
    if 行 is None:
        raise 止めた(f"{前の段を書いてから}（{対象} の 7_段 の行が無い＝「{前}」の終わりに "
                    f"月次/段の関所.py 終える --段 {前[:1]} を打つ）")
    今 = str(行.get("段") or "")
    if 今 == 段の口.止めた:
        raise 止めた(f"{前の段が済んでいない}（{対象} は 7_段 で 止めた）")
    if _順.get(今, -1) < _順[名]:
        raise 止めた(f"{前の段が済んでいない}（{対象} の 7_段 の段は「{今 or '空'}」・"
                    f"足りない物: {行.get('足りない物') or '無し'}・次にやること: {行.get('次にやること') or '無し'}）")
    return 行


def 終える(口, 会社の置き場: dict, 支給月: str, 回: str, 段, *, 状態: str = "", 今日: str, 回す=None) -> dict:
    """段の終わり: 関所を通り、今の段を見て 7_段 へ 1 行を書く（試しでも書く・ほかは書かない）。返り: 見た段＋書いた手順の数。"""
    入る(口, 会社の置き場, 支給月, 回, 段)
    見た = 段の口.段を見る(見る.事実を集める(口, 会社の置き場, 支給月, 回, 状態=状態, 回す=回す))
    見た["書いた"] = len(見る.書く(口, 会社の置き場, 見た, 今日, 会社の置き場.get("会社の一覧の格子")))
    return 見た


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="毎月の流れの段の入口と終わりの関所（7_段）")
    ap.add_argument("する", choices=("入る", "終える"))
    ap.add_argument("--段", required=True)
    ap.add_argument("--会社", required=True)
    ap.add_argument("--支給月", required=True)
    ap.add_argument("--回", required=True)
    ap.add_argument("--根")
    ap.add_argument("--鍵の変数名", default=drive口.鍵の変数名の既定)
    a = ap.parse_args(argv)
    def 返す(out: dict, code: int) -> int:
        print(json.dumps(out, ensure_ascii=False, indent=1))
        return code
    根 = a.根 or os.environ.get(drive口.根の変数名の既定)
    if not 根:
        return 返す({"赤": [f"根: --根 か 環境の変数 {drive口.根の変数名の既定} が要る"]}, 2)
    try:
        段の名(a.段)
        口 = drive口.開く(鍵の変数名=a.鍵の変数名)
        from drive口 import 置き場 as 置
        会社の置き場 = 置.会社の置き場(口, 根, a.会社)
        if a.する == "入る":
            行 = 入る(口, 会社の置き場, a.支給月, a.回, a.段)
            return 返す({"通った": 段の名(a.段), "7_段": 行}, 0)
        状態 = 見る.状態を読む(会社の置き場.get("会社の一覧の格子") or [], 会社の置き場["顧客ID"])
        return 返す(終える(口, 会社の置き場, a.支給月, a.回, a.段, 状態=状態, 今日=date.today().isoformat()), 0)
    except 止めた as e:
        return 返す({"赤": [str(e)]}, 2)
    except Exception as e:  # noqa: BLE001  見られない・書けない＝止める（id は伏せる）
        return 返す({"赤": 出.伏せる([f"{type(e).__name__}: {e}"])}, 2)


if __name__ == "__main__":
    sys.exit(main())
