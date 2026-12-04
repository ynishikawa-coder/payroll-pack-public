"""移しの部品「締まった勤怠」（W12）: 台帳の 6_計算の結果（人ごと）（前の形の 人ごとの月の数字 と同居の 締めの記録）の行を、
新しい形の 締まった勤怠（人ごとの月の数字の列〔状態を除く〕＋締めの列 締めの状態・締めた日・締めた時のパックの版・締め直しの理由）の
1 人 1 月 1 行へ畳んで移す案を出す（docs/設計/締めと計算.md §8）。

  - 同じ 会社・支給月・NO の行（持ち主の行と締めの行）を 1 行へ畳む。締めの状態 の字は 締まった→締めた へ読み替える。
  - 1 行に 2 つの役の値を持つ行（前の形の同居のタブで同じ行に締めの列を書いた行）も、同じ鍵の組として同じ道で畳む。
  - 同じ列に違う値を持つ組・先に同じ鍵で違う行が在る組は移さず、誤りと問う物にする（どちらかを選ばない）。
  - 新しい形に列の無い値（残る問いの番号・型に無い列）を持つ行は消さず、問う物にする（値を落とさない）。
  - 前の形の 状態（仮・確認済）は新しい形で意図して無くした列（docs/設計/締めと計算.md §5 の 芯/集計＝状態・仮 を外し 締めで足りない物 に
    替えた）＝ほかに列の無い値が無く先に同じ行が在れば、ほかの行と同じく消す物にする。消す前の字は 道具/移しを当てる.py が
    当てる前にシートを丸ごと 9_履歴 へ控え、消す直前に行が読んだままかを照らす（2026-12-04 本番の移しが 状態 だけの行で終われなかった
    ＝原因の台帳 42ca40dcf63881279d01d9f6e28ae678）。
移すのは 2 回の当てに分ける（住民税 と同じ）: 1 回目は 締まった勤怠 へ足す（無ければタブを作る）だけ。2 回目は同じ行が在る時だけ
元の行を消す。どこで落ちても値は元か先に在る。移した後は元に行が無い（か問う物の行だけ）＝もう一度点検しても当てる案は出ない。
出す字に人の名・値・id を入れない（台帳の名・タブ・行・支給月だけ）。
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


def 畳む案(格子, 先の格子) -> list[dict]:
    """前の形の格子・締まった勤怠 の格子 → 組ごとの案 [{"鍵", "行たち": [行目], "足す行"|None, "消す": [行目], "問い": [(行目, 列, 訳)],
    "誤り": 訳|None}]。純な組み。"""
    g = [list(r) for r in (格子 or [])]
    if len(g) < 2:
        return []
    h = [_字(c) for c in g[0]]
    列 = list(形.締まった勤怠の列)
    先 = [list(r) for r in (先の格子 or [])]
    先の頭 = [_字(c) for c in 先[0]] if 先 else 列
    先の行 = {}
    for r in 先[1:]:
        d = {c: (_字(r[i]) if i < len(r) else "") for i, c in enumerate(先の頭) if c}
        先の行.setdefault(tuple(d.get(k, "") for k in 形.締まった勤怠の鍵), []).append(tuple(d.get(c, "") for c in 列))
    組: dict[tuple, list] = {}
    for n, r in enumerate(g[1:], start=2):
        d = {c: (_字(r[i]) if i < len(r) else "") for i, c in enumerate(h) if c}
        if not any(d.values()):
            continue
        組.setdefault(tuple(d.get(k, "") for k in 形.締まった勤怠の鍵), []).append((n, d))
    out = []
    for 鍵, 行たち in 組.items():
        x = {"鍵": 鍵, "行たち": [n for n, _ in 行たち], "足す行": None, "消す": [], "問い": [], "誤り": None}
        out.append(x)
        新: dict[str, str] = {}
        違う = []
        for _, d in 行たち:
            for c in 列:
                v = d.get(c, "")
                if c == "締めの状態":
                    v = 形.状態の読み替え.get(v, v)
                if not v:
                    continue
                if 新.get(c, v) != v:
                    違う.append(c)
                新.setdefault(c, v)
        if 違う:
            x["誤り"] = f"同じ人と月の行が違う値を持つ（{'・'.join(dict.fromkeys(違う))}）"
            for n, _ in 行たち:
                x["問い"].append((n, "・".join(dict.fromkeys(違う)), "どちらの値が正しいか（違う行は消す）"))
            continue
        行 = tuple(新.get(c, "") for c in 列)
        在る = 先の行.get(鍵, [])
        # 先の行が元の値を全部同じ字で持てば移した後（締めの行を先に消し、列の無い値を持つ行だけが残った組も同じ）
        if 在る and 行 not in 在る and any(all(not v or y[k] == v for k, v in enumerate(行)) for y in 在る):
            在る = [行]
        if 在る and 行 not in 在る:
            x["誤り"] = f"{型の口.タブの名(型の口.名('台帳'), '締まった勤怠')} に同じ人と月の違う行が在る"
            x["問い"].append((行たち[0][0], "・".join(形.締まった勤怠の鍵), "どちらの行が正しいか（違う行は消す）"))
            continue
        if not 在る:
            x["足す行"] = list(行)
            continue
        for n, d in 行たち:   # 2 回目: 先に同じ行が在る＝新しい形に列の無い値（無くした 状態 を除く）を持たない行だけ消す
            残す = [c for c, v in d.items() if v and c not in 列 and c != 形.前の形の状態]
            if 残す:
                x["問い"].append((n, "・".join(残す), "新しい形に列の無い値（消さずに残した）＝要るか・どこへ置くか"))
            else:
                x["消す"].append(n)
    return out


def 照らす(場) -> None:
    r, 点 = 場.結果, 場.点
    設定 = 型の口.名(置き場の口.設定の役)
    設定id = 場.物[型の口.Driveの名(置き場の口.設定の役)]
    try:
        置き場, _ = 型の口.登録の表を読む(置き場の口.タブを読む(場.口, 設定id, 設定, "置き場"), "置き場")
    except Exception:  # noqa: BLE001 — 置き場の誤りは点検の本体が出す
        return
    鍵 = 型の口.顧客IDの列()
    for p in 置き場:
        if not 型の口.台帳の名か(p["物"]):
            continue
        c, sid = p[鍵], p["ID"]
        タブたち = 場.口.タブを並べる(sid)
        D = 形.前の形の人ごとのタブ
        if D not in タブたち:
            continue
        格子 = 場.口.表を読む(sid, f"'{D}'!A1:ZZ")
        E = 形.締まった勤怠のタブ
        在る = E in タブたち
        先の格子 = 場.口.表を読む(sid, f"'{E}'!A1:ZZ") if 在る else []
        作った = False
        for x in 畳む案(格子, 先の格子):
            if not (x["足す行"] or x["消す"] or x["問い"] or x["誤り"]):
                continue
            r.誤り(c, "前の形の人ごとの月の数字", f"{p['物']} の「{D}」の {x['鍵'][1]}・{len(x['行たち'])} 行")
            if x["誤り"]:
                r.誤り(c, "締まった勤怠へ移せない", f"{p['物']} の「{D}」の {x['鍵'][1]}: {x['誤り']}")
            for n, 列, 問い in x["問い"]:
                r.案(c, "問う物", {"本": p["物"], "タブ": D, "行": n, "列": 列, "問い": 問い})
            if x["足す行"] is not None:   # 1 回目: 足すだけ（元は触らない）
                if not 在る and not 作った:
                    作った = True
                    r.案(c, "書く物", {"本": p["物"], "タブ": E, "する": "タブを作る", "列": "・".join(形.締まった勤怠の列),
                                      "訳": "新しい形の締まった勤怠（人ごとの月の数字の名を変え、締めの記録の列を畳む）"},
                         {"シート": sid, "作るタブ": E, "見出し": list(形.締まった勤怠の列)})
                r.案(c, "書く物", {"本": p["物"], "タブ": E, "する": "行を足す", "支給月": x["鍵"][1],
                                  "訳": f"{D} の同じ人と月の行を畳む"},
                     {"シート": sid, "タブ": E, "足す行": x["足す行"], "読んだ表": [list(y) for y in 先の格子]})
                continue
            for n in x["消す"]:   # 2 回目: 同じ行が 締まった勤怠 に在る時だけ元を消す
                生 = list(格子[n - 1]) if n <= len(格子) else []
                r.案(c, "消す物", {"本": p["物"], "タブ": D, "行": n, "訳": f"{E} へ移した行"},
                     点._行の当て(sid, D, {"_行": n, "_生": 生}))
