"""移しを当てる — 道具/移しの点検.py の案（書く物・消す物）を、そのまま事務所の Drive へ当てる 1 命令。

既定は乾いた回し: 何を広げる・書く・足す・消すかを会社（顧客ID）ごとに並べるだけで、Drive へは書かない。
広げる＝書く・足すセルがタブの格子（行の数 × 列の数）の外に在る時、そのタブの格子を要る大きさまで広げる（drive口 格子を広げる。
実の Sheets は格子の外のセルへの書きを 400 で拒む）。広げる物の無い案の印は前と同じ。
`--当てる` の時だけ書く。書く字を組むのは点検の 1 か所（管理表.py 月の段 の手順も点検が渡す）で、ここは組み直さない。

当てる順と守り:
  0. タブを作る＝型に在るのに Drive に無いタブ（案の `_当て` に `作るタブ` と `見出し`）。当てる時に一番先にタブを足して見出しを書く
     （その後の 書く・足す が新しいタブへ書ける）。照らしは「まだ無い事」（在れば何も書かずに止める＝ほかの人が作った物を上書きしない）。
  1. 点検を回し直し、案の `_当て`（点検の時に読んだ行の生の字）を受ける。
  2. 書く前に、当てる行を全部読み直して点検の時の行と照らす（書く物・消す物は行の全部の列・管理表の月の表に足す物は
     タブの全部の行）。1 つでも違えば何も書かずに止める（ほかの人・ほかの窓が書いた物を上書きしない）。
     同じ行を書いて消す案・同じセルへ違う字を書く案も、当てずに止める。
  3. タブを作る → 格子を広げる → セルを書く → 管理表の月の表へ行を足す → 行を消す。月のフォルダは作らない（点検の「月のフォルダが無い」は当てない に並べる＝
     中身の無い月の空のフォルダを作らない。月のフォルダは その月の勤怠を置く人が作る）。
     消すのはシートのタブごとに下の行から（上の行を先に消すと下の行の番号がずれる）。消す口（drive口 行を消す）も、
     今の行が読んだ行と全部の列で同じ時だけ消す。drive口 の口の消しは既定で閉じている（消せない で止まる）＝main が
     消しを開けた口（drive口.消しを開く(口, "道具/移しを当てる.py")）で開けた口を 当てる へ渡す（表 drive口.消してよい命令 の 1 行）。
  控え: 3 の前に、当てる案が触るシートの全部（事務所に 1 冊の物＝マスタ・管理表 など と、会社の物＝年の台帳 など）を 1 冊ずつ、
     前の値ごと事務所の根/9_履歴/ へ丸ごと写す（drive口/置き場.py の控えの口＝名を組むのはその口・消す日を付けない。会社の物の
     元の名は `<顧客ID>_<本>`）。案に 本 が無く控えの名が決まらない物を触る案は、乾いた回しから止める（控えの無い物を書かない）。
     1 冊でも控えが置けなければ何も当てずに止める（記録も置かない＝当てた物が無い）。控えの名は乾いた回しにも出す。
  4. 当てた回ごとに 1 つ、事務所の根/9_履歴/ へ記録（いつ・顧客ID・書いた数・消した数）を置く（名の形は Drive の型.md §2 口の記録）。
     途中で止まった時も、それまでに当てた数と止まった訳（赤の型の名と状態の番号だけ・id や URL を出さない）を記録に置いてから止まる。
  問う物（値が決まらず人に聞く物）と、点検が道だけを示す物（締めの記録＝③ 勤怠の締め を当てる）は並べるだけで当てない。

Google へ打つ間は drive口 の実の口が決める（Sheets の 1 分の枠・429 の打ち直し＝drive口/_google.py の 1 か所）。この道具は間を数えない。
出す「Google へ打った頼みの数」は実の口が打った数（打ち直し・続きの頁も含む・点検の読みも含む）。
出す字に Drive の id・鍵・読んだ行の中身を入れない（タブ・行・列・支給月・項目の名・数だけ）。

使い方: python 道具/移しを当てる.py [--根 <事務所の根の id>] [--会社 <顧客ID>] [--本 <本>] [--タブ <タブ>] [--セル <セル>]
                                  [--行 <行>] [--当てる] [--印 <乾いた回しの印>]
      python 道具/移しを当てる.py --Driveの版を書く [--根 <事務所の根の id>] [--当てる]
  根は --根 か環境の変数 PAYROLL_OFFICE_ROOT_ID。鍵は drive口.開く が環境から読む（値は出さない）。代わりの人（委任）で開く時は --代理の人の変数名 <宛名を持つ環境の変数の名>。
  --本・--タブ・--セル・--行 を渡すと、点検の案のうちその全部に合う案だけを当てる（案は組み直さず選ぶだけ。乾いた回しで出す字の
  本・タブ・セル・行 の値で渡す。行は 書く物のセルの行も合う）。値が当てる案（書く・足す・消す）に無ければ、何が無いかを言って止める。
  --印 は絞った後の案の印（乾いた回しを同じ絞りで回して出た印を渡す）。
  --印 を渡すと、乾いた回しで見た案と今の案が同じ時だけ当てる（違えば止める）。
  --Driveの版を書く は点検の案を当てず、管理表「既定」の「Drive の版」の行（所は 型の口.Driveの版の所 の 1 か所）の
  今の値をパックの版の印（型の口.版＝vX.Y.Z の字のまま）にする 1 つだけをする。行が無ければ足し、同じなら何もしない。
  作業中のパック（版が vX.Y.Z+未リリース）は、写しの印の在る Drive（道具/写しを作る.py の写し）にだけ書く（本番は止める）。
  既定は乾いた回し（何をするかを出すだけ）。--当てる の時だけ、管理表を 9_履歴 へ控えてから書き、記録を置く。
  Drive をパックの版の型へ移し終えた後に 1 度回す物（照らすのは drive口/置き場.py の 事務所の物・違えば何も回さない）。
  版を照らさずに事務所の物を引くのはこの命令だけ（版の違う Drive に版を書く道は 1 つ＝ほかの命令は版が違えば止まる）。
  終わりの値: 0＝済んだ（当てる物が無い時も）・2＝読めない／渡した会社・絞りが案に無い・3＝照らして違う／当てる途中で止まった。
"""
from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import sys
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

根 = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(根))

import drive口  # noqa: E402
from drive口 import 置き場 as 置き場の口  # noqa: E402
from 初期設定 import 型の口  # noqa: E402
from 芯 import 字 as 芯の字  # noqa: E402

_spec = importlib.util.spec_from_file_location("移しの点検_当てる", 根 / "道具" / "移しの点検.py")
点 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(点)

記録の頭 = "移しを当てた記録_"   # 名の形の正本は docs/設計/Drive の型.md §2「口の記録」の行
日本 = ZoneInfo("Asia/Tokyo")


class 止める(RuntimeError):
    """照らして違う・案が食い違う・当てる途中で落ちた。訳に id と行の中身を入れない。"""


月のフォルダの道 = 点.月のフォルダの道   # 正本は 移しの点検.py（点検の案と当てない理由で同じ字）


def _表(x: dict) -> dict:
    """案の出す字（`_` で始まる鍵を落とす＝id・読んだ行を出さない）。"""
    return {k: v for k, v in x.items() if not k.startswith("_")}


絞りの鍵 = ("本", "タブ", "セル", "行")   # 案の出す字の鍵（乾いた回しで見える値で絞る）


def _案の値(x: dict, k: str) -> str:
    """案 x の 絞りの鍵 k の字。行は 消す物の 行 か、書く物のセルの行（`_当て` の 行）。"""
    v = x.get(k)
    if v is None and k == "行":
        v = (x.get("_当て") or {}).get("行")
    return "" if v is None else str(v).strip()


def _合う(x: dict, 絞り: dict) -> bool:
    return all(_案の値(x, k) == v for k, v in 絞り.items())


def _絞る(計画: dict, 絞り: dict) -> None:
    """計画の案を 絞り の全部に合う物だけに選ぶ（組み直さない＝点検の案の物そのもの）。値が当てる案に無い・合わせると合う案が無い
    なら 止める（何が無いかを言う）。当てない・問う物も同じ絞りで選ぶ（見せる字を絞った案に揃える）。"""
    当てる案 = [x for p in 計画.values() for k in ("タブを作る", "書く", "足す", "消す") for x in p[k]]
    無い = [f"{k}「{v}」" for k, v in 絞り.items() if not any(_案の値(x, k) == v for x in 当てる案)]
    if 無い:
        raise 止める("絞りの " + "・".join(無い) + " が当てる案（書く・足す・消す）に無い（乾いた回しで出た案の値で渡す）")
    if not any(_合う(x, 絞り) for x in 当てる案):
        raise 止める("絞り（" + "・".join(f"{k}「{v}」" for k, v in 絞り.items()) + "）を全部合わせると合う当てる案が無い")
    for p in 計画.values():
        for k in ("タブを作る", "書く", "足す", "消す", "当てない", "問う物"):
            p[k] = [x for x in p[k] if _合う(x, 絞り)]


def 計画を組む(口, 結果: dict, 会社: str | None = None, 絞り: dict | None = None) -> dict:
    """点検の結果（当てる用）→ {顧客ID: {広げる, 書く, 足す, 消す, 当てない, 問う物}}。会社 を渡せばその顧客ID だけ。
    絞り（{本・タブ・セル・行: 字}）を渡せば、その全部に合う案だけ（`_絞る`。広げる は絞った後の案から決める）。
    広げる＝書く・足す先のセルがタブの格子（行の数 × 列の数）の外になるタブ。口 で今の格子を読む（シートごとに 1 度）。
    格子の外へは Google が 400（exceeds grid limits）で書かない＝当てる時に先に広げてから書く。"""
    if 会社 is not None and 会社 not in 結果:
        raise 止める(f"顧客ID「{会社}」が点検の結果に無い（管理表「会社」の顧客ID で渡す）")
    out = {}
    for c, v in 結果.items():
        if 会社 is not None and c != 会社:
            continue
        p = {"タブを作る": [], "書く": [], "足す": [], "消す": [], "当てない": [], "問う物": list(v["問う物"])}
        for x in v["書く物"]:
            t = x.get("_当て")
            if t is None:
                p["当てない"].append(x)
            elif "作るタブ" in t:
                p["タブを作る"].append(x)
            elif "セル" in t:
                p["書く"].append(x)
            elif "足す行" in t:
                p["足す"].append(x)
            elif "親" in t:   # 月のフォルダを作る案＝中身の無い月の空のフォルダになる＝当てない（人が勤怠を置く時に作る）
                p["当てない"].append({**_表(x), "道": 月のフォルダの道})
            else:
                p["当てない"].append(x)
        for x in v["消す物"]:
            (p["消す"] if x.get("_当て") is not None else p["当てない"]).append(x)
        out[c] = p
    絞り = {k: str(v).strip() for k, v in (絞り or {}).items() if v is not None}
    if 絞り:
        _絞る(out, 絞り)
    _広げる物を足す(口, out)
    return out


def _広げる物を足す(口, 計画: dict) -> None:
    """書く・足す先に要る格子を (シート, タブ) ごとに集め、今の格子より大きいタブを 広げる に置く
    （同じタブを 2 社が書く時は先の会社に 1 つ）。"""
    要る: dict[tuple, list] = {}
    作る = _作るタブ(計画)
    for c, p in 計画.items():
        p["広げる"] = []
        for x in p["書く"]:
            t = x["_当て"]
            行, 列 = drive口.要る格子(t["セル"], [[x["値"]]])
            k = (t["シート"], t["タブ"])
            v = 要る.setdefault(k, [c, 0, 0])
            v[1], v[2] = max(v[1], 行), max(v[2], 列)
        for x in p["足す"]:
            t = x["_当て"]
            k = (t["シート"], t["タブ"])
            v = 要る.setdefault(k, [c, 0, 0])   # 足す（行を差し込む）は行が格子を超えてよい＝列だけ要る
            v[2] = max(v[2], len(t["足す行"]))
    格子: dict[str, dict] = {}
    for (シート, タブ), (c, 行, 列) in 要る.items():
        if (シート, タブ) in 作る:   # 作るタブは Google が付ける格子から（まだ無いタブの格子を読まない）
            今行, 今列 = drive口.新しいタブの格子
        else:
            if シート not in 格子:
                格子[シート] = 口.格子を読む(シート)
            今行, 今列 = 格子[シート].get(タブ, (0, 0))
        if 行 > 今行 or 列 > 今列:
            広げた行, 広げた列 = max(今行, 行), max(今列, 列)
            計画[c]["広げる"].append({
                "タブ": タブ, "今": f"{今行} 行 × {今列} 列", "広げて": f"{広げた行} 行 × {広げた列} 列",
                "_当て": {"シート": シート, "タブ": タブ, "行の数": 広げた行, "列の数": 広げた列,
                          "列を広げる": 広げた列 > 今列, "行を広げる": 広げた行 > 今行}})


def _作るタブ(計画: dict) -> set[tuple]:
    return {(x["_当て"]["シート"], x["_当て"]["作るタブ"]) for p in 計画.values() for x in p.get("タブを作る", ())}


当てる種 = ("タブを作る", "広げる", "書く", "足す", "消す")   # 当てる順（作る＝タブを足して見出しを書く が一番先）


def 当てる数(計画: dict) -> int:
    return sum(len(p.get(k, ())) for p in 計画.values() for k in 当てる種)


def 印(計画: dict) -> str:
    """案の全部（読んだ行の字を含む）の印。乾いた回しで見た案と当てる案が同じかを照らす。
    広げる・タブを作る は在る時だけ入れる（その物の無い案の印は、それを足す前と同じ）。"""
    字 = json.dumps({c: {k: p[k] for k in 当てる種 if k in ("書く", "足す", "消す") or p.get(k)}
                    for c, p in 計画.items()},
                   ensure_ascii=False, sort_keys=True, default=str)
    return hashlib.sha256(字.encode("utf-8")).hexdigest()[:16]


def 見せる(計画: dict) -> dict:
    """乾いた回しで出す字（id・読んだ行の中身を落とす）。"""
    return {c: {"数": {"列を広げる": sum(1 for x in p["広げる"] if x["_当て"]["列を広げる"]),
                       "行を広げる": sum(1 for x in p["広げる"] if x["_当て"]["行を広げる"]),
                       **{k: len(p.get(k, ())) for k in ("タブを作る", "書く", "足す", "消す", "当てない", "問う物")}},
                **{k: [_表(x) for x in p.get(k, ())] for k in ("タブを作る", "広げる", "書く", "足す", "消す", "当てない", "問う物")}}
            for c, p in 計画.items()}


def _末を落とす(格子) -> list[list]:
    g = [list(r) for r in (格子 or [])]
    while g and not any(str(c if c is not None else "").strip() for c in g[-1]):
        g.pop()
    return g


def _食い違い(計画: dict) -> list[str]:
    """同じ行を書いて消す・同じセルへ違う字を書く・同じ行を 2 度消す案。"""
    out = []
    セル, 消す = {}, set()
    for c, p in 計画.items():
        for x in p["消す"]:
            t = x["_当て"]
            k = (t["シート"], t["タブ"], t["行"])
            if k in 消す:
                out.append(f"{c}: 「{t['タブ']}」の {t['行']} 行目を 2 度消す案")
            消す.add(k)
    for c, p in 計画.items():
        for x in p["書く"]:
            t = x["_当て"]
            if (t["シート"], t["タブ"], t["行"]) in 消す:
                out.append(f"{c}: 「{t['タブ']}」の {t['行']} 行目を書いて消す案")
            k = (t["シート"], t["タブ"], t["セル"])
            if k in セル and セル[k] != x["値"]:
                out.append(f"{c}: 「{t['タブ']}」の {t['セル']} へ違う字を 2 つ書く案")
            セル[k] = x["値"]
    return out


def 照らす(口, 計画: dict) -> list[str]:
    """当てる前に今の Drive を読み直し、点検の時と違う所を返す（空なら当ててよい）。タブは 1 度ずつ読む。"""
    違い = _食い違い(計画)
    読んだ: dict[tuple, list] = {}
    作る = _作るタブ(計画)
    並び: dict[str, list] = {}
    for c, p in 計画.items():
        for x in p.get("タブを作る", ()):
            t = x["_当て"]
            if t["シート"] not in 並び:
                並び[t["シート"]] = 口.タブを並べる(t["シート"])
            if t["作るタブ"] in 並び[t["シート"]]:
                違い.append(f"{c}: 「{t['作るタブ']}」タブが点検の後に在る（作らない）")

    def 今の表(シート, タブ):
        if (シート, タブ) in 作る:   # まだ無いタブ＝作った後の中身は見出しだけ（作る の照らしが無い事を見る）
            return []
        k = (シート, タブ)
        if k not in 読んだ:
            読んだ[k] = 口.表を読む(シート, drive口.範囲(タブ))
        return 読んだ[k]

    for c, p in 計画.items():
        for 何 in ("書く", "消す"):
            for x in p[何]:
                t = x["_当て"]
                g = 今の表(t["シート"], t["タブ"])
                今 = g[t["行"] - 1] if t["行"] <= len(g) else []
                if not drive口.同じ行(今, t["読んだ行"]):
                    違い.append(f"{c}: 「{t['タブ']}」の {t['行']} 行目が点検の時と違う")
        for x in p["足す"]:
            t = x["_当て"]
            今, 前 = _末を落とす(今の表(t["シート"], t["タブ"])), _末を落とす(t["読んだ表"])
            if (t["シート"], t["タブ"]) in 作る:
                前 = []   # 作るタブへ足す案は、読んだ表を見出しの前の空と見る
            if len(今) != len(前) or not all(drive口.同じ行(a, b) for a, b in zip(今, 前)):
                違い.append(f"{c}: 「{t['タブ']}」の行が点検の時と違う（行を足さない）")
    return list(dict.fromkeys(違い))


def _記録を置く(口, 根id: str, 記録: dict, 今: datetime) -> str:
    名 = 型の口.名("履歴")
    在る = 口.名で引く(根id, 名)
    親 = 在る["id"] if 在る else 口.フォルダを作る(根id, 名)
    file名 = f"{記録の頭}{今:%Y-%m-%d_%H%M%S}.json"
    口.ファイルを置く(親, file名, json.dumps(記録, ensure_ascii=False, indent=1).encode("utf-8"), "application/json")
    return file名


def _控える先(口, 根id: str, 計画: dict) -> list[tuple[str, str]]:
    """当てる案が触るシートの全部 → [(顧客ID か "", 本)]。事務所の根の直下の物（事務所に 1 冊の物）は ("", その名)（型の並び）、
    会社の物（年の台帳 など）は (顧客ID, 本)。案に 本 の無い会社の物は控えられない＝控えの無い物を書かない（乾いた回しから 止める）。
    控えは版を照らす口（drive口/置き場.py 事務所の物を控える・会社の物を控える）だけで写す。"""
    触る: dict[str, tuple] = {}
    for c, p in 計画.items():
        for k in 当てる種:
            for x in p.get(k, ()):
                前 = 触る.get(x["_当て"]["シート"])
                if 前 is None or not 前[1]:   # 広げる の案は 本 を持たない＝同じシートの書く・足す の案の 本 を使う
                    触る[x["_当て"]["シート"]] = (c, x.get("本", ""))
    事務所 = 置き場の口.事務所の物(口, 根id)
    out = [("", 名) for 名, i in 事務所.items() if i in 触る]
    ほか = [(c, 本) for i, (c, 本) in 触る.items() if i not in 事務所.values()]
    無い = sorted({c for c, 本 in ほか if not 本})
    if 無い:
        raise 止める(f"控えられない会社の物を書く案が在る（{'・'.join(無い)}・案に 本 が無い）＝控えの無い物は書かない")
    return out + sorted(set(ほか))


def 控える物(口, 根id: str, 計画: dict) -> list[str]:
    """当てる案（タブを作る・広げる・書く・足す・消す）が触るシートの全部の控えの元の名（会社の物は `<顧客ID>_<本>`）。"""
    return [f"{c}_{本}" if c else 本 for c, 本 in _控える先(口, 根id, 計画)]


def 当てる(口, 根id: str, 計画: dict, *, 今: datetime | None = None) -> dict:
    """照らして同じなら、触る事務所の物を 9_履歴 へ控えてから当てる → 記録。違う・控えが置けなければ何も書かずに 止める。
    途中で落ちたら、そこまでを記録に置いて 止める。"""
    今 = 今 or datetime.now(日本)
    違い = 照らす(口, 計画)
    if 違い:
        raise 止める("点検の後に変わった所が在る＝何も当てずに止める（点検から回し直す）: " + "／".join(違い))
    数 = {c: {"作ったタブ": 0, "広げたタブ": 0, "書いた": 0, "足した行": 0, "消した": 0} for c, p in 計画.items()
          if any(p.get(k) for k in 当てる種)}
    if not 数:
        return {"記録": None, "数": {}}
    try:   # 書く前に控える（控えが 1 冊でも置けなければ当てない）
        控え = [置き場の口.会社の物を控える(口, 根id, c, 本, 今) if c else 置き場の口.事務所の物を控える(口, 根id, 本, 今)
              for c, 本 in _控える先(口, 根id, 計画)]   # 名を組み・版を照らすのは置き場の口（控えの名）
    except Exception as e:  # noqa: BLE001 — 訳は型の名と状態の番号・id と URL を出さない
        raise 止める(f"当てる前の控えを 9_履歴 に置けない（{_訳(e)}）＝何も当てずに止める") from None
    訳 = None
    try:
        for c, p in 計画.items():   # タブを作って見出しを書く（後の 書く・足す が新しいタブへ書ける）
            for x in p.get("タブを作る", ()):
                t = x["_当て"]
                口.タブを足す(t["シート"], [t["作るタブ"]])
                口.表へ書く(t["シート"], drive口.範囲(t["作るタブ"], "A1"), [list(t["見出し"])])
                数[c]["作ったタブ"] += 1
        for c, p in 計画.items():   # 格子の外へは書けない＝書く・足す より先に広げる（大きさを決める頼み＝打ち直してよい）
            for x in p["広げる"]:
                t = x["_当て"]
                口.格子を広げる(t["シート"], t["タブ"], t["行の数"], t["列の数"])
                数[c]["広げたタブ"] += 1
        for c, p in 計画.items():
            for x in p["書く"]:
                t = x["_当て"]
                口.表へ書く(t["シート"], drive口.範囲(t["タブ"], t["セル"]), [[x["値"]]])
                数[c]["書いた"] += 1
        for c, p in 計画.items():
            for x in p["足す"]:
                t = x["_当て"]
                口.表へ足す(t["シート"], drive口.範囲(t["タブ"]), [list(t["足す行"])])
                数[c]["足した行"] += 1
        消す = sorted(((c, x["_当て"]) for c, p in 計画.items() for x in p["消す"]),
                    key=lambda ct: (ct[1]["シート"], ct[1]["タブ"], -ct[1]["行"]))
        for c, t in 消す:   # タブごとに下の行から（上を先に消すと下の行の番号がずれる）
            口.行を消す(t["シート"], t["タブ"], t["行"], list(t["読んだ行"]))
            数[c]["消した"] += 1
    except Exception as e:  # noqa: BLE001 — 当てた所までを記録に残してから止める（訳は型の名と状態の番号・id と URL を出さない）
        訳 = _訳(e)
    記録 = {"いつ": 今.isoformat(timespec="seconds"), "道具": "道具/移しを当てる.py", "印": 印(計画), "控え": 控え, "会社": 数}
    if 訳:
        記録["止まった"] = 訳
    名 = _記録を置く(口, 根id, 記録, 今)
    if 訳:
        raise 止める(f"当てる途中で止まった（{訳}）。当てた所までを 9_履歴/{名} に置いた。点検から回し直す")
    return {"記録": 名, "控え": 控え, "数": 数}


def Driveの版の案(口, 根id: str) -> dict:
    """管理表「既定」の「Drive の版」の行を、パックの版の印にする案（書かない）。作業中のパック（+未リリース）の版は、写しの印の
    在る Drive（道具/写しを作る.py の写し）にだけ書く＝印の無い Drive（本番）は 止める。
    {"する": "無い"|"書く"|"足す", "前": 今の字, "後": パックの版, "_当て": 当てる時の所}。所は 型の口.Driveの版の所 の 1 か所。
    パックの版が読めない・見出しが無い・同じ項目の行が 2 つ以上在る時は 止める（選ばずに止める）。"""
    版 = 型の口.版()
    if not 版:
        raise 止める("パックの版の印が読めない（CHANGELOG.md の版の節）＝Drive の版を書かない")
    所 = 型の口.Driveの版の所()
    物 = 置き場の口._版を照らさずに事務所の物を引く(口, 根id)   # 版の違う Drive に版を書く道はここだけ（照らすと書けない）
    if 型の口.作業中の版か(版) and not 置き場の口.Driveの版と写しを読む(口, 物)[1]:   # 作業中の版は写しにだけ書く（台帳 U1）
        raise 止める(置き場の口.作業中は写しだけの訳(版) + "＝Drive の版を書かない")
    drive口.記録の根を決める(口, 根id)   # 書いた記録の置き場は門を通った後に決める（止めた本番には書かない）
    シートid = 物[型の口.Driveの名(所["シート"])]
    タブ = 型の口.タブの名(所["シート"], 所["タブ"])
    格子 = 置き場の口.タブを読む(口, シートid, 型の口.名(所["シート"]), 所["タブ"])
    頭 = [str(x).strip() for x in (格子[0] if 格子 else [])]
    if 所["項目の列"] not in 頭 or 所["値の列"] not in 頭:
        raise 止める(f"{型の口.タブの本(所['シート'], 所['タブ'])} の見出しに「{所['項目の列']}」「{所['値の列']}」が無い")
    i, j = 頭.index(所["項目の列"]), 頭.index(所["値の列"])
    行たち = [n for n, 行 in enumerate(格子[1:], start=2) if len(行) > i and str(行[i]).strip() == 所["項目"]]
    if len(行たち) > 1:
        raise 止める(f"{タブ} に「{所['項目']}」の行が {len(行たち)} つ在る（どれかを選ばずに止める）")
    当て = {"シート": シートid, "タブ": タブ, "読んだ格子": [list(r) for r in 格子]}
    if not 行たち:
        足す行 = [""] * len(頭)
        足す行[i], 足す行[j] = 所["項目"], 版
        return {"する": "足す", "前": "", "後": 版, "_当て": dict(当て, 足す行=足す行)}
    n = 行たち[0]
    前 = str(格子[n - 1][j]).strip() if len(格子[n - 1]) > j else ""
    if 前 == 版:
        return {"する": "無い", "前": 前, "後": 版, "_当て": 当て}
    return {"する": "書く", "前": 前, "後": 版, "_当て": dict(当て, セル=f"{芯の字.列の字(j + 1)}{n}")}


def Driveの版を書く(口, 根id: str, 案: dict, *, 今: datetime | None = None) -> dict:
    """案を当てる。読み直した格子が案の時と違えば何も書かずに 止める。書く前に管理表を 9_履歴 へ控え、書いた後に記録を置く。"""
    if 案["する"] == "無い":
        return {"記録": None, "控え": []}
    今 = 今 or datetime.now(日本)
    所 = 型の口.Driveの版の所()
    t = 案["_当て"]
    今の = 置き場の口.タブを読む(口, t["シート"], 型の口.名(所["シート"]), 所["タブ"])
    if len(今の) != len(t["読んだ格子"]) or any(not drive口.同じ行(a, b) for a, b in zip(t["読んだ格子"], 今の)):
        raise 止める(f"{t['タブ']} が案を組んだ後に変わった＝何も書かずに止める（乾いた回しから回し直す）")
    try:
        控え = [置き場の口._版を照らさずに控える(口, 根id, 型の口.Driveの名(所["シート"]), 今)]
    except Exception as e:  # noqa: BLE001 — 訳は型の名と状態の番号・id と URL を出さない
        raise 止める(f"書く前の控えを 9_履歴 に置けない（{_訳(e)}）＝何も書かずに止める") from None
    if 案["する"] == "書く":
        口.表へ書く(t["シート"], drive口.範囲(t["タブ"], t["セル"]), [[案["後"]]])
    else:
        口.表へ足す(t["シート"], drive口.範囲(t["タブ"]), [list(t["足す行"])])
    記録 = {"いつ": 今.isoformat(timespec="seconds"), "道具": "道具/移しを当てる.py --Driveの版を書く",
            "控え": 控え, "Drive の版": {"する": 案["する"], "前": 案["前"], "後": 案["後"]}}
    return {"記録": _記録を置く(口, 根id, 記録, 今), "控え": 控え}


def _Driveの版の回し(a, 口, 今) -> int:
    try:
        根id = 置き場の口.根を受け取る(a.根)
        間 = 口 if 口 is not None else drive口.開く(代理の人の変数名=a.代理の人の変数名)
        案 = Driveの版の案(間, 根id)
    except 止める as e:
        print(f"止めた: {e}", file=sys.stderr)
        return 2
    except Exception as e:  # noqa: BLE001 — 訳に id・鍵を入れない（型の名と訳だけ）
        print(f"読めない: {_訳(e)}", file=sys.stderr)
        return 2
    out = {"乾いた回し": not a.当てる, "Drive の版": {k: 案[k] for k in ("する", "前", "後")}}
    if a.当てる:
        try:
            out["当てた"] = Driveの版を書く(間, 根id, 案, 今=今)
        except 止める as e:
            print(json.dumps(out, ensure_ascii=False, indent=1))
            print(f"止めた: {e}", file=sys.stderr)
            return 3
        except Exception as e:  # noqa: BLE001 — 訳に id を入れない
            print(json.dumps(out, ensure_ascii=False, indent=1))
            print(f"止めた: 書く途中で読めない・書けない（{_訳(e)}）。乾いた回しから回し直す", file=sys.stderr)
            return 3
    print(json.dumps(out, ensure_ascii=False, indent=1))
    return 0


def _訳(e: Exception) -> str:
    """出す訳。この道具と drive口 が組む訳（id を入れない決まり）はそのまま、ほかの物は型の名と状態の番号だけ（drive口.訳 の 1 か所）。"""
    return drive口.訳(e, (止める, 置き場の口.引けない))


def 消しを開けた口(口):
    """口の消しを、この命令の名で開けた口（表の命令が消しを開くのは、この file のここ 1 か所＝tests/test_骨.py が照らす）。"""
    return drive口.消しを開く(口, "道具/移しを当てる.py")


def main(argv=None, *, 口=None, 今: datetime | None = None) -> int:
    p = argparse.ArgumentParser(description="移しの点検の案を Drive へ当てる（既定は乾いた回し）")
    p.add_argument("--根", default=None, help="事務所の根の id（無ければ環境の変数 PAYROLL_OFFICE_ROOT_ID）")
    p.add_argument("--代理の人の変数名", help="代わりの人（委任）の宛名が入った環境の変数の名（値は渡さない）")
    p.add_argument("--会社", default=None, help="この顧客ID だけ当てる")
    for k in 絞りの鍵:
        p.add_argument(f"--{k}", default=None, help=f"案をこの{k}の物だけに絞る（乾いた回しで出た字で渡す）")
    p.add_argument("--当てる", action="store_true", help="書く（無ければ並べるだけ）")
    p.add_argument("--印", default=None, help="乾いた回しで出た印（当てる時に案が同じかを照らす）")
    p.add_argument("--Driveの版を書く", action="store_true",
                   help="点検の案を当てず、管理表「既定」の「Drive の版」をパックの版の印にするだけ（--当てる の時だけ書く）")
    a = p.parse_args(argv)
    if a.Driveの版を書く:
        if a.会社 or a.印 or any(getattr(a, k) for k in 絞りの鍵):
            print("止めた: --Driveの版を書く は --会社・--印・絞りと一緒に渡さない", file=sys.stderr)
            return 2
        return _Driveの版の回し(a, 口, 今)
    try:
        根id = 置き場の口.根を受け取る(a.根)
        間 = 消しを開けた口(drive口.移しを開く(口 if 口 is not None else drive口.開く(代理の人の変数名=a.代理の人の変数名),
                                             "道具/移しを当てる.py"))
        結果 = 点.点検(点.読む口(間), 根id, 当てる用=True)
        計画 = 計画を組む(間, 結果, a.会社, {k: getattr(a, k) for k in 絞りの鍵})
        控えの物 = 控える物(間, 根id, 計画) if 当てる数(計画) else []
    except 止める as e:   # 渡した会社・絞りが案に無い（訳は顧客ID と絞りの字だけ）
        print(f"止めた: {e}", file=sys.stderr)
        return 2
    except Exception as e:  # noqa: BLE001 — 訳に id・鍵を入れない（型の名と訳だけ）
        print(f"読めない: {_訳(e)}", file=sys.stderr)
        return 2
    今の印 = 印(計画)
    out = {"乾いた回し": not a.当てる, "印": 今の印, "当てる前に 9_履歴 へ控える": 控えの物, "会社": 見せる(計画)}
    if a.当てる:
        if a.印 is not None and a.印 != 今の印:
            print(f"止めた: 印が違う（乾いた回しの後に案が変わった）。乾いた回しから回し直す", file=sys.stderr)
            return 3
        try:
            out["当てた"] = 当てる(間, 根id, 計画, 今=今)
        except 止める as e:
            print(json.dumps(out, ensure_ascii=False, indent=1))
            print(f"止めた: {e}", file=sys.stderr)
            return 3
        except Exception as e:  # noqa: BLE001 — 照らす・記録を置く で落ちた（訳に id を入れない）
            print(json.dumps(out, ensure_ascii=False, indent=1))
            print(f"止めた: 照らす・記録を置く途中で読めない・書けない（{_訳(e)}）。点検から回し直す", file=sys.stderr)
            return 3
    out["Google へ打った頼みの数"] = getattr(間, "打った数", None)   # 実の口が打った数（数えない口は null）
    print(json.dumps(out, ensure_ascii=False, indent=1))
    print("、".join(f"{c}: タブを作る {v['数']['タブを作る']}・列を広げる {v['数']['列を広げる']}・行を広げる {v['数']['行を広げる']}・書く {v['数']['書く'] + v['数']['足す']}・消す {v['数']['消す']}"
                   f"・当てない {v['数']['当てない']}・問う {v['数']['問う物']}" for c, v in out["会社"].items())
          or "当てる物は無い", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
