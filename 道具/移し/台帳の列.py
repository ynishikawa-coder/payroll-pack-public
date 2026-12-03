"""移しの部品「台帳の列」（K13 の台帳の列）: 会社の年の台帳（台帳_<支給年>）のタブの見出しを、型（初期設定/型.json の台帳）に
右の端の列を足した版へそろえる案を出す。名を持たない（型と `月次/台帳の形` の 1 か所から引く）＝型の終わりに列を足した版
（例 人ごとの月の数字 の 曜日の法定内残業:月〜日）は、同じ道で今ある年の台帳に足す。

台帳へ書く口（月次/台帳へ書く._今の見出し）は見出しを列の名で照らす（並びは問わない）が、型の列が 1 つでも無ければ止める。この部品は:
  - 型に在って今の見出しに無い列を、右の端へ足す（列の名を書く・値は空。並びが型と違っても問わない）。
  - 型に無い列・同じ名の列が 2 つ在る → 書かずに問う物（どの列が正か人が直す）。
足した後は見出しが型と同じ＝もう一度点検しても案は出ない（2 度当てても変わらない）。出す字に値・id を入れない。
"""
from __future__ import annotations

import sys
from pathlib import Path

根 = Path(__file__).resolve().parents[2]
if str(根) not in sys.path:
    sys.path.insert(0, str(根))

from drive口 import 置き場 as 置き場の口  # noqa: E402
from 初期設定 import 型の口  # noqa: E402
from 月次 import 台帳の形  # noqa: E402
from 芯 import 字 as 芯の字  # noqa: E402


def _字(v) -> str:
    return "" if v is None else str(v).strip()


def 足す列(今の見出し: list, 型の見出し: list[str]) -> list[tuple[str, str]] | None:
    """今の見出し → 右の端へ足す [(セル, 列の名)]（足す物が無ければ []・並びは問わない＝書く口は名で照らす）。
    型に無い列・同じ名の列が 2 つ在れば None（書かずに問う）。純な組み。"""
    h = [_字(c) for c in (今の見出し or [])]
    while h and not h[-1]:
        h.pop()
    型 = list(型の見出し)
    if any(c not in 型 for c in h) or len(set(h)) != len(h):
        return None
    無い = [c for c in 型 if c not in h]
    return [(f"{芯の字.列の字(len(h) + 1 + n)}1", c) for n, c in enumerate(無い)]


def _台帳の役() -> dict[str, list[str]]:
    """Drive のタブを持つ台帳の役 → 型の見出し（書く口が通す見出し）。"""
    台帳 = 型の口.名("台帳")
    return {役: list(台帳の形.見出し(役)) for 役, (シート, _) in 台帳の形.タブたち.items() if シート == 台帳}


def 照らす(場) -> None:
    r = 場.結果
    設定 = 型の口.名(置き場の口.設定の役)
    設定id = 場.物[型の口.Driveの名(置き場の口.設定の役)]
    try:
        置き場, _ = 型の口.登録の表を読む(置き場の口.タブを読む(場.口, 設定id, 設定, "置き場"), "置き場")
    except Exception:  # noqa: BLE001 — 置き場の誤りは点検の本体が出す
        return
    鍵 = 型の口.顧客IDの列()
    役たち = _台帳の役()
    for p in 置き場:
        if not 型の口.台帳の名か(p["物"]):
            continue
        c, sid = p[鍵], p["ID"]
        タブたち = 場.口.タブを並べる(sid)
        for 役, 型 in 役たち.items():
            D = 台帳の形.在るタブの名(役, タブたち)
            if D not in タブたち:
                continue   # タブの有無は点検の本体（型のタブが無い）が見る
            格子 = 場.口.表を読む(sid, f"'{D}'!A1:ZZ")
            if not any(_字(c) for c in (格子[0] if 格子 else [])) and any(
                    _字(c) for 行 in 格子[1:] for c in 行):
                r.誤り(c, "台帳の見出しが型の外", f"{p['物']} の「{D}」")
                r.案(c, "問う物", {"本": p["物"], "タブ": D, "列": "見出し",
                                  "問い": "見出しが無いのに値が在る＝列の意味を確かめるまで補わない"})
                continue
            案 = 足す列(格子[0] if 格子 else [], 型)
            if 案 is None:
                r.誤り(c, "台帳の見出しが型の外", f"{p['物']} の「{D}」")
                r.案(c, "問う物", {"本": p["物"], "タブ": D, "列": "見出し",
                                  "問い": "見出しに型に無い列か同じ名の列が 2 つ在る＝どの列が正か人が直す"})
                continue
            for セル, 列 in 案:
                r.誤り(c, "台帳の列が無い", f"{p['物']} の「{D}」の {列}")
                r.案(c, "書く物", {"本": p["物"], "タブ": D, "セル": セル, "列": 列, "前": "", "値": 列,
                                  "訳": "型（初期設定/型.json の台帳）の右の端の列（値は空）"},
                     場.点._セルの当て(sid, D, セル, 格子))
