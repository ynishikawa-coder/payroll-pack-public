"""移しの部品「既定のタブ」（W12・docs/設計/締めと計算.md §8）: 管理表の前の形のタブ 8_既定 の行を、新しい形のタブ
（型の 既定＝8_事務所の既定）へ移す案を出す。Drive にタブの名を変える口が無いので、移しは「新しいタブを作って行を足す → 同じ行が
在る時だけ元の行を消す」の 2 回の当て（住民税・締まった勤怠 と同じ）。どこで落ちても値は元か先に在る。

  - 版のセル（Drive の版・写しの行）は 道具/移しを当てる.py の --Driveの版を書く が先に移す（版を照らす口は新しいタブを読む＝
    移さないと点検もできない）。その時は元の格子を丸ごと新しいタブへ書き、版のセルだけ新しい版にする（`版を書く格子` が組む）。
  - 点検の時は、新しいタブに同じ行が在る元の行を消す。版の行は新しいタブに同じ項目の行が在れば消す（前の値は --Driveの版を書く の
    控えと記録に在る）。新しいタブに無い行は足す。同じ 項目・適用開始 で値の違う行・新しいタブに列の無い値は消さずに問う。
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

from drive口 import 置き場 as 置き場の口  # noqa: E402
from 初期設定 import 型の口  # noqa: E402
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


def 版を書く格子(格子, 版: str) -> list[list[str]]:
    """元の格子（見出しつき）→ 新しいタブへ丸ごと書く格子（版の行の値だけ 版 にし、無ければ末に足す）。純な組み。
    見出しに項目の列・値の列が無い・版の行が 2 つ以上在れば ValueError（選ばずに止める）。"""
    所 = 型の口.Driveの版の所()
    g = [list(r) for r in (格子 or [])]
    頭 = [_字(c) for c in (g[0] if g else [])]
    if 所["項目の列"] not in 頭 or 所["値の列"] not in 頭:
        raise ValueError(f"{形.前の形の既定のタブ} の見出しに「{所['項目の列']}」「{所['値の列']}」が無い")
    i, j = 頭.index(所["項目の列"]), 頭.index(所["値の列"])
    行たち = [n for n, r in enumerate(g[1:], start=1) if len(r) > i and _字(r[i]) == 所["項目"]]
    if len(行たち) > 1:
        raise ValueError(f"{形.前の形の既定のタブ} に「{所['項目']}」の行が {len(行たち)} つ在る")
    if 行たち:
        r = g[行たち[0]]
        r.extend([""] * (j + 1 - len(r)))
        r[j] = 版
    else:
        r = [""] * len(頭)
        r[i], r[j] = 所["項目"], 版
        g.append(r)
    return g


def 移す案(前の格子, 先の格子) -> dict:
    """元（8_既定）の格子・先（8_事務所の既定）の格子（無ければ []）→ {"作る": 見出し|None, "足す": [(行目, 先の見出しの並びの行)],
    "消す": [行目], "問い": [(行目, 列, 訳)]}。純な組み。"""
    所 = 型の口.Driveの版の所()
    前 = [list(r) for r in (前の格子 or [])]
    先 = [list(r) for r in (先の格子 or [])]
    out = {"作る": None, "足す": [], "消す": [], "問い": []}
    if len(前) < 2:
        return out
    前の頭 = [_字(c) for c in 前[0]]
    if not 先:
        out["作る"] = _末を落とす(前[0])
        先の頭 = out["作る"]
    else:
        先の頭 = [_字(c) for c in 先[0]]
    先の行 = [{c: (_字(r[k]) if k < len(r) else "") for k, c in enumerate(先の頭) if c} for r in 先[1:]]
    版の項目 = (所["項目"], 所["写しの項目"])
    項目 = 所["項目の列"]
    for n, r in enumerate(前[1:], start=2):
        d = {c: (_字(r[k]) if k < len(r) else "") for k, c in enumerate(前の頭) if c}
        if not any(d.values()):
            continue
        外 = [c for c, v in d.items() if v and c not in 先の頭]
        if 外:
            out["問い"].append((n, "・".join(外), "新しいタブに列の無い値（消さずに残した）＝要るか・どこへ置くか"))
            continue
        if any(all(x.get(c, "") == v for c, v in d.items()) and not any(v for c, v in x.items() if c not in d)
               for x in 先の行):
            out["消す"].append(n)   # 2 回目: 同じ行が新しいタブに在る
            continue
        if d.get(項目) in 版の項目 and any(x.get(項目) == d.get(項目) for x in 先の行):
            out["消す"].append(n)   # 版の行は新しいタブの値が正（前の値は --Driveの版を書く の控えと記録に在る）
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
    if not (案["足す"] or 案["消す"] or 案["問い"]):
        return
    c = 点.事務所   # 事務所に 1 冊の物（会社に付かない）
    r.誤り(c, "前の形の既定のタブ", f"{管} の「{D}」に {len(案['足す']) + len(案['消す']) + len(案['問い'])} 行")
    for n, 列, 問い in 案["問い"]:
        r.案(c, "問う物", {"本": 管, "タブ": D, "行": n, "列": 列, "問い": 問い})
    if 案["作る"] is not None and 案["足す"]:
        r.案(c, "書く物", {"本": 管, "タブ": E, "する": "タブを作る", "列": "・".join(案["作る"]),
                          "訳": f"新しい形の事務所の既定（{D} の名を変える）"},
             {"シート": sid, "作るタブ": E, "見出し": list(案["作る"])})
    for n, 行 in 案["足す"]:
        r.案(c, "書く物", {"本": 管, "タブ": E, "する": "行を足す", "行": n, "訳": f"{D} の行を移す"},
             {"シート": sid, "タブ": E, "足す行": 行, "読んだ表": [list(y) for y in 先の格子]})
    for n in 案["消す"]:
        生 = list(格子[n - 1]) if n <= len(格子) else []
        r.案(c, "消す物", {"本": 管, "タブ": D, "行": n, "訳": f"{E} へ移した行"},
             点._行の当て(sid, D, {"_行": n, "_生": 生}))
