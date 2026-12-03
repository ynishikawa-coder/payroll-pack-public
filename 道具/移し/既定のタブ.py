"""移しの部品「既定のタブ」（W12・docs/設計/締めと計算.md §8）: 管理表の前の形のタブ 8_既定 の行を、新しい形のタブ
（型の 既定＝8_事務所の既定）へ移す案を出す。Drive にタブの名を変える口が無いので、移しは「新しいタブを作って行を足す → 同じ行が
在る時だけ元の行を消す」の 2 回の当て（住民税・締まった勤怠 と同じ）。どこで落ちても値は元か先に在る。

  - 版のセル（Drive の版・写しの行）も元の値のまま移す。移しの文脈はこの部品の callback で旧タブから版を読めるので、
    点検を通すために版を先に書く必要はない。全ての移行を確かめた後に --Driveの版を書く が版だけを最後に書く。
  - 点検の時は、新しいタブに同じ行が在る元の行を消す。新しいタブに無い行は足す。版・写しの印も含め、同じ 項目・適用開始 で
    値の違う行・新しいタブに列の無い値は消さずに問う。
  - 移した後の元のタブは見出しの行だけが残る＝もう一度点検しても当てる案は出ない（タブを消す口は無い・残った空のタブは事務所が消す）。
出す字に値・id を入れない（タブ・行・項目の名だけ）。
"""
from __future__ import annotations

import sys
from pathlib import Path

根 = Path(__file__).resolve().parents[2]
for p in (根,):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))

from drive口 import 置き場 as 置き場の口, 見出しを移す途中か  # noqa: E402
from 初期設定 import 型の口  # noqa: E402
from 芯.字 import 列の字  # noqa: E402
from 道具.移し import _新しい形 as 形  # noqa: E402


def _字(v) -> str:
    return "" if v is None else str(v).strip()


def _末を落とす(r) -> list[str]:
    x = [_字(c) for c in (r or [])]
    while x and not x[-1]:
        x.pop()
    return x


def 前のタブを引く(タブたち: list[str]) -> str | None:
    """管理表のタブの名たち → 移す元（前の形のタブ）の名。元が無ければ None（移す物が無い）。"""
    return 形.前の形の既定のタブ if 形.前の形の既定のタブ in タブたち else None


def 新しいタブ() -> str:
    return 形.既定のタブ


def 移す案(前の格子, 先の格子) -> dict:
    """元（8_既定）の格子・先（8_事務所の既定）の格子（無ければ []）→ {"作る": 見出し|None, "足す": [(行目, 先の見出しの並びの行)],
    "消す": [行目], "問い": [(行目, 列, 訳)]}。純な組み。"""
    所 = 型の口.Driveの版の所()
    前 = [list(r) for r in (前の格子 or [])]
    先 = [list(r) for r in (先の格子 or [])]
    out = {"作る": None, "足す": [], "消す": [], "問い": []}
    if not 前 or not any(_字(c) for r in 前 for c in r):
        return out
    前の頭 = [_字(c) for c in 前[0]]
    for 名, 頭 in (("前のタブ", 前の頭), ("新しいタブ", [_字(c) for c in (先[0] if 先 else [])])):
        if any(c and 頭.count(c) > 1 for c in 頭):
            out["問い"].append((1, "見出し", f"{名}の見出しが重なる（列を選ばずに残した）＝正しい見出しを確かめる"))
            return out
    if 所["項目の列"] not in 前の頭 or 所["値の列"] not in 前の頭:
        out["問い"].append((1, "見出し", "前のタブに項目・値の見出しが無い＝列の意味を確かめる"))
        return out
    if 見出しを移す途中か(前, 先):
        out["作る"] = _末を落とす(前[0])
        先の頭 = out["作る"]
    else:
        先の頭 = [_字(c) for c in 先[0]]
    先の行 = [{c: (_字(r[k]) if k < len(r) else "") for k, c in enumerate(先の頭) if c} for r in 先[1:]]
    項目 = 所["項目の列"]
    版の項目 = (所["項目"], 所["写しの項目"])
    for n, r in enumerate(前[1:], start=2):
        d = {c: (_字(r[k]) if k < len(r) else "") for k, c in enumerate(前の頭) if c}
        if not any(d.values()):
            continue
        外 = [c for c, v in d.items() if v and c not in 先の頭]
        if 外:
            out["問い"].append((n, "見出し", f"新しいタブに列の無い値が {len(外)} 列（消さずに残した）＝要るか・どこへ置くか"))
            continue
        if any(all(x.get(c, "") == v for c, v in d.items()) and not any(v for c, v in x.items() if c not in d)
               for x in 先の行):
            out["消す"].append(n)   # 2 回目: 同じ行が新しいタブに在る
            continue
        if d.get(項目) in 版の項目 and any(x.get(項目) == d.get(項目) for x in 先の行):
            out["問い"].append((n, 項目, "新しいタブに版または写しの印の違う行が在る（消さずに残した）＝どちらが正しいか"))
            continue
        鍵 = (d.get(項目, ""), d.get("適用開始", ""))
        if d.get(項目) and any((x.get(項目, ""), x.get("適用開始", "")) == 鍵 for x in 先の行):
            out["問い"].append((n, 項目, "新しいタブに同じ項目・適用開始で値の違う行が在る＝どちらが正しいか（違う行は消す）"))
            continue
        out["足す"].append((n, [d.get(c, "") for c in 先の頭]))   # 1 回目: 足すだけ（元は触らない）
    return out


def 照らす(場) -> None:
    r, 点 = 場.結果, 場.点
    管 = 型の口.Driveの名(置き場の口.設定の役)
    sid = 場.物[管]
    タブたち = 場.口.タブを並べる(sid)
    D = 前のタブを引く(タブたち)
    if D is None:
        return
    E = 新しいタブ()
    格子 = 場.口.表を読む(sid, f"'{D}'!A1:ZZ")
    在る = E in タブたち
    先の格子 = 場.口.表を読む(sid, f"'{E}'!A1:ZZ") if 在る else []
    案 = 移す案(格子, 先の格子)
    if not (案["作る"] is not None or 案["足す"] or 案["消す"] or 案["問い"]):
        return
    c = 点.事務所   # 事務所に 1 冊の物（会社に付かない）
    r.誤り(c, "前の形の既定のタブ", f"{管} の「{D}」に {len(案['足す']) + len(案['消す']) + len(案['問い'])} 行")
    for n, 列, 問い in 案["問い"]:
        r.案(c, "問う物", {"本": 管, "タブ": D, "行": n, "列": 列, "問い": 問い})
    if 案["作る"] is not None:
        if not 在る:
            r.案(c, "書く物", {"本": 管, "タブ": E, "する": "タブを作る", "列": "・".join(案["作る"]),
                              "訳": f"新しい形の事務所の既定（{D} の名を変える）"},
                 {"シート": sid, "作るタブ": E, "見出し": list(案["作る"])})
        else:   # タブを作った直後に中断した場合。空のままの見出しだけを書き、再開できるようにする
            for k, 値 in enumerate(案["作る"], start=1):
                セル = f"{列の字(k)}1"
                r.案(c, "書く物", {"本": 管, "タブ": E, "セル": セル, "値": 値, "訳": f"{D} の見出しを移す"},
                     点._セルの当て(sid, E, セル, 先の格子))
    for n, 行 in 案["足す"]:
        r.案(c, "書く物", {"本": 管, "タブ": E, "する": "行を足す", "行": n, "訳": f"{D} の行を移す"},
             {"シート": sid, "タブ": E, "足す行": 行, "読んだ表": [list(y) for y in 先の格子]})
    for n in 案["消す"]:
        生 = list(格子[n - 1]) if n <= len(格子) else []
        r.案(c, "消す物", {"本": 管, "タブ": D, "行": n, "訳": f"{E} へ移した行"},
             点._行の当て(sid, D, {"_行": n, "_生": 生}))
