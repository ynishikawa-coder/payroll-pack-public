"""移しの部品「計算の結果」（K29）: 台帳の同居のタブ 6_計算の結果（人ごと）で、1 行に 2 つの役（人ごとの月の数字・締めの記録）の
値を持つ行を、役ごとの 2 行へ分ける案を出す。

型（初期設定/型.json の台帳）が正: タブの持ち主は 人ごとの月の数字（`同じタブ` の持ち主）で、締めの記録はそのタブに同居する
別の行（頭の 4 列 会社・支給月・NO・氏名 と締めの列）。行がどちらの役かは、その役だけの列（`月次/台帳の形.自分だけの列`＝書く口・
読む口と同じ 1 か所）に値が在るかで見分ける。前の形で 1 行に両方を書いた行は、読む口（出口/出す.py・月次/台帳へ書く.py）が
「両方の役の値を持つ」で止める（空と読まない）＝この部品が分ける:
  - 1 回目: 頭の 4 列と締めの記録だけの列の値を持つ行を 1 つ足す（見出しの並びのまま）。元の行は触らない。
  - 2 回目（同じ締めの行がもう在る時だけ）: 元の行の締めの記録だけの列のセルを空にする（持ち主の行のまま残る）。
  足す と 空にする を同じ回に出すと、移しを当てる は 書く（空にする）を 足す より先に当てる＝足す前に落ちれば値が消え、次の点検にも
  出ない。2 回に分ければ、どこで落ちても値は元か先のどちらかに在り、点検し直すとまた案が出る。
2 回当てた後は 1 行に 2 つの役を持つ行が無い＝もう一度点検しても案は出ない。
出す字に人の名・値・id を入れない（台帳の名・タブ・行・支給月だけ）。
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

持ち主, 同居 = "人ごとの月の数字", "締めの記録"


def _字(v) -> str:
    return "" if v is None else str(v).strip()


def 分ける案(格子) -> list[dict]:
    """同居のタブの格子 → [{"行": 行目, "空にする": [列], "足す行": [見出しの並びの字]}]。純な組み。"""
    g = [list(r) for r in (格子 or [])]
    if not g:
        return []
    h = [_字(c) for c in g[0]]
    A = [c for c in 台帳の形.自分だけの列(持ち主) if c in h]
    B = [c for c in 台帳の形.自分だけの列(同居) if c in h]
    if not A or not B:
        return []
    頭 = [c for c in 台帳の形.見出し(同居) if c not in B and c in h]   # 2 つの役が分け合う頭の列（会社・支給月・NO・氏名）
    行たち = [{c: (_字(r[i]) if i < len(r) else "") for i, c in enumerate(h) if c} for r in g[1:]]
    在る = {tuple(d.get(c, "") for c in h) for d in 行たち}
    out, 足した = [], set()
    for n, d in enumerate(行たち, start=2):
        if not (any(d.get(c) for c in A) and any(d.get(c) for c in B)):
            continue
        新 = tuple(d.get(c, "") if c in 頭 or c in B else "" for c in h)
        if 新 in 足した:
            continue   # 同じ中身の行を同じ回で 2 度足さない（2 つ目は 1 つ目が収まった次の回に空にする）
        足した.add(新)
        out.append({"行": n, "空にする": [c for c in B if d.get(c)], "足す行": None if 新 in 在る else list(新)})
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
        D = 台帳の形.在るタブの名(持ち主, タブたち)
        if D not in タブたち:
            continue
        格子 = 場.口.表を読む(sid, f"'{D}'!A1:ZZ")
        h = [_字(x) for x in 格子[0]] if 格子 else []
        for x in 分ける案(格子):
            r.誤り(c, "1 行に 2 つの役", f"{p['物']} の「{D}」の {x['行']} 行目")
            if x["足す行"] is not None:   # 1 回目: 締めの行を足すだけ（元は触らない＝足す前に落ちても値は元に残り、次の点検でまた出る）
                r.案(c, "書く物", {"本": p["物"], "タブ": D, "する": "行を足す", "訳": f"{同居} の行（頭の列と締めの列）"},
                     {"シート": sid, "タブ": D, "足す行": x["足す行"], "読んだ表": [list(y) for y in 格子]})
                continue
            for 列 in x["空にする"]:   # 2 回目: 同じ締めの行が在る時だけ元の締めの列を空にする
                セル = f"{点._列の字(h, 列)}{x['行']}"
                r.案(c, "書く物", {"本": p["物"], "タブ": D, "セル": セル, "列": 列, "前": "（締めの値）", "値": "",
                                  "訳": f"{同居} の行へ分ける（{持ち主} の行には持たない）"},
                     点._セルの当て(sid, D, セル, 格子))
