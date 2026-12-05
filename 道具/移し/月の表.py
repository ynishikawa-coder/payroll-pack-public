#!/usr/bin/env python3
"""移し/月の表 — 前の形の管理表（1_月の状況・2_賞与の状況・7_段・出した物）を 月の表 へ移す 1 命令。

既定は乾いた回し（読むだけ・足す行と当てない物を出す）。`--当てる --印 <乾いた回しの印>` の時だけ、
管理表を 9_履歴 へ控えて（控え_<YYYY-MM-DD>_<HHMMSS>_<元の名>）から 月の表 へ行を足し、9_履歴 へ記録を置く。
前のタブは消さない（消すのは戻せない＝オーナーが決める）。在る 月の表 の行（同じ 顧客ID×支給年月×回）は上書きしない。

顧客ごとの扱いはコードに置かず、規則（JSON のファイル・Drive の値）で渡す:
  {"字の直し": {"<前の字>": "<顧客ID>"},
   "出した扱い": [{"顧客ID": …, "まで": "YYYYMM"}],        # まで の月までの行を起こす（済んだ日は記録の在る段だけ）・まで より後の記録は持ち越さない
   "前の形で済み": [{"顧客ID": …, "から": "YYYYMM", "まで": "YYYYMM"}],  # 範囲の全部の月（回=月）を 止まり=前の形で済み（済んだ日は記録の在る段だけ）
   "空から": [{"顧客ID": …, "支給年月": "YYYYMM"}]}       # その月を空の行（①から）で起こす・その月から後の記録は持ち越さない
段の済んだ日（8 桁）は前の記録の 更新日 の一番早い日: ①原本=済・②確認ページ=お答え待ち／お答えいただいた・③お答えいただいた・
④集計=済・⑤計算=済 か 取り込み=済・⑥納品=済 か 7_段 の 段=済み か 出した物 の行。規則の無い会社で 7_段 が 止めた なら 止まり=止めた（訳＝足りない物）。

規則の置き場: 事務所の Drive の 9_履歴/月の表の規則_<日>.json（`--規則の日 <日>`・顧客ごとの扱いは repo に置かない＝事務所の Drive）。
記録に読んだ規則の名を残す（手元の file から読む道は持たない）。

使い方: python 道具/移し/月の表.py [--根 <id>] --規則の日 <日> [--当てる --印 <印>] [--代理の人の変数名 <名>]
終わりの値: 64＝使い方の誤り（知らない旗・要る引数が無い＝人に聞かず命令を直す）・0＝済んだ・2＝読めない・3＝印が違う／止めた。出す字に Drive の id を入れない。
"""
from __future__ import annotations

import hashlib
import json
import re
import sys
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

根の場所 = Path(__file__).resolve().parents[2]
if str(根の場所) not in sys.path:
    sys.path.insert(0, str(根の場所))
import 口の引数  # noqa: E402  (使い方の誤りは終わりの値 64)

import drive口  # noqa: E402
from 芯.字 import 列の字 as 列字  # noqa: E402
from drive口 import 置き場 as 置き場の口  # noqa: E402
from 初期設定 import 型の口  # noqa: E402
from 管理表 import 管理表 as 表  # noqa: E402
from 管理表 import 月の状態 as 状態  # noqa: E402
from 芯 import 支給月の字  # noqa: E402

日本 = ZoneInfo("Asia/Tokyo")
記録の頭 = "移し_月の表の記録_"
規則の頭 = "月の表の規則_"   # 9_履歴 の規則の file の名の頭（名は 月の表の規則_<日>.json）
前のタブ = {"月": "1_月の状況", "賞与": "2_賞与の状況", "段": "7_段"}   # 移す元（今の型.json には無い前の形の名）
段 = 表.段たち
回の名 = {"給与": "月", "月": "月", "賞与": "賞与", "": "月"}


class 止める(RuntimeError):
    """印が違う・管理表が無い。訳に id を入れない。"""

def _終わりまで(書く: list) -> list:
    """[(範囲, 値)] の頭のセルだけの範囲に終わりを付ける（'タ'!A5 → 'タ'!A5:F7）。まとめ書きの前の値の照らしと読み返しは
    渡した範囲だけを読む＝頭のセルだけでは 1 つのセルしか照らさない（Sheets の batchGet と同じ）。"""
    out = []
    for r, v in 書く:
        頭, _, セル = r.rpartition("!")
        if ":" not in セル:
            行, 列 = drive口.要る格子(セル, v)
            r = f"{頭}!{セル}:{列字(列)}{行}"
        out.append((r, v))
    return out



def _年月(v) -> str | None:
    x = 支給月の字.置き場の字を読む(str(v or "").strip())
    if x:
        return 支給月の字.字にする(x[0], x[1], "年月")
    x = 支給月の字.読む(v)
    return None if x is None else 支給月の字.字にする(*x, "年月")


def _対象年月(v) -> str:
    x = 支給月の字.置き場の字を読む(str(v or "").strip())
    if not x:
        return ""
    年, 月, M = x
    return f"{年 if M <= 月 else 年 - 1:04d}{M:02d}"


def _日(v) -> str:
    s = re.sub(r"\D", "", str(v or ""))
    return s if len(s) == 8 else ""


def _行たち(格子) -> list[dict]:
    格子 = [list(r) for r in (格子 or [])]
    if not 格子:
        return []
    h = [str(c).strip() for c in 格子[0]]
    return [{k: str(r[i]).strip() if i < len(r) else "" for i, k in enumerate(h)} for r in 格子[1:] if any(str(c).strip() for c in r)]


def _月たち(から: str, まで: str) -> list[str]:
    a, b = int(から[:4]) * 12 + int(から[4:]) - 1, int(まで[:4]) * 12 + int(まで[4:]) - 1
    return [f"{n // 12:04d}{n % 12 + 1:02d}" for n in range(a, b + 1)]


def 組む(格子たち: dict, 会社の一覧の格子, 規則: dict | None = None, 今の月の表=None, 今日: str = "") -> dict:
    """純な組み（Drive を開かない）。格子たち＝{タブの名: 格子}（1_月の状況・2_賞与の状況・7_段・出した物 のうち在る物）。
    返り: {"足す": [月の表の行（見出しの順の辞書）], "当てない": [{"顧客ID","支給年月","回","訳"}]}。"""
    規則 = 規則 or {}
    直し = {str(k).strip(): str(v).strip() for k, v in (規則.get("字の直し") or {}).items()}
    一覧 = 表.会社の一覧を読む(会社の一覧の格子)
    h = 表.見出し(表.月の表)
    出した = {r["顧客ID"]: _年月(r["まで"]) for r in 規則.get("出した扱い") or []}
    済み = {r["顧客ID"]: _月たち(_年月(r["から"]), _年月(r["まで"])) for r in 規則.get("前の形で済み") or []}
    空 = {}
    for r in 規則.get("空から") or []:
        空.setdefault(r["顧客ID"], []).append(_年月(r["支給年月"]))
    記録: dict[tuple, dict] = {}
    当てない = []

    def 刻む(鍵, i, 日):
        x = 記録.setdefault(鍵, {"日": {}, "止めた": None, "対象年月": ""})
        if 日 and (i not in x["日"] or 日 < x["日"][i]):
            x["日"][i] = 日
        return x

    def 鍵(r, 回):
        c = r.get("顧客ID", "")
        c = 直し.get(c, c)
        ym = _年月(r.get("支給月") or r.get("支給年月"))
        if ym is None:
            当てない.append({"顧客ID": c, "支給年月": r.get("支給月", ""), "回": 回, "訳": "支給月が読めない"})
            return None
        return (c, ym, 回)

    for 回, タブ in (("月", 前のタブ["月"]), ("賞与", 前のタブ["賞与"])):
        for r in _行たち(格子たち.get(タブ)):
            k = 鍵(r, 回)
            if not k:
                continue
            d = _日(r.get("更新日"))
            x = 刻む(k, None, "")
            x["対象年月"] = x["対象年月"] or _対象年月(r.get("支給月"))
            確 = r.get("確認ページ", "")
            for i, 当たる in ((0, r.get("原本") == "済"), (1, 確 in ("お答え待ち", "お答えいただいた")),
                            (2, 確 == "お答えいただいた"), (3, r.get("集計") == "済"),
                            (4, r.get("計算") == "済" or r.get("取り込み") == "済"), (5, r.get("納品") == "済")):
                if 当たる:
                    刻む(k, i, d)
    for r in _行たち(格子たち.get(前のタブ["段"])):
        k = 鍵(r, 回の名.get(r.get("回", ""), r.get("回", "")))
        if not k:
            continue
        x = 刻む(k, None, "")
        if r.get("段") == "済み":
            刻む(k, 5, _日(r.get("更新日")))
        elif r.get("段") == 表.止めた:
            x["止めた"] = r.get("足りない物", "")
    for r in _行たち(格子たち.get(表.Driveのタブ("出した物"))):
        k = 鍵(r, 回の名.get(r.get("回", ""), r.get("回", "")))
        if k:
            刻む(k, 5, _日(r.get("更新日")))
    記録.pop(None, None)

    起こす: dict[tuple, dict] = {}
    for (c, ym, 回), x in 記録.items():
        if c in 出した and ym > 出した[c]:
            continue
        if any(ym >= s for s in 空.get(c, []) if 回 == "月"):
            continue
        止 = 訳 = ""
        if c in 済み and 回 == "月" and ym in 済み[c]:
            止 = 表.前の形で済み
        elif x["止めた"] is not None and c not in 出した:
            止, 訳 = 表.止めた, x["止めた"]
        起こす[(c, ym, 回)] = {"日": x["日"], "止まり": 止, "止まりの訳": 訳, "対象年月": x["対象年月"]}
    for c, 月たち in 済み.items():
        for ym in 月たち:
            起こす.setdefault((c, ym, "月"), {"日": {}, "止まり": 表.前の形で済み, "止まりの訳": "", "対象年月": ""})
    for c, 月たち in 空.items():
        for ym in 月たち:
            起こす[(c, ym, "月")] = {"日": {}, "止まり": "", "止まりの訳": "", "対象年月": ""}

    在る = 在る鍵(今の月の表)
    足す = []
    for (c, ym, 回), x in sorted(起こす.items()):
        if c not in 一覧:
            当てない.append({"顧客ID": c, "支給年月": ym, "回": 回, "訳": "会社の一覧に無い顧客ID"})
            continue
        try:
            本番 = 表.本番対象か(一覧[c], ym)
        except 表.拒む:
            当てない.append({"顧客ID": c, "支給年月": ym, "回": 回, "訳": "本番開始支給月が読めない（除外・作成しない）"})
            continue
        if not 本番:
            当てない.append({"顧客ID": c, "支給年月": ym, "回": 回, "訳": "本番開始支給月より前（対象外）", "済み": True})
            continue
        if (c, ym, 回) in 在る:
            当てない.append({"顧客ID": c, "支給年月": ym, "回": 回, "訳": f"{表.Driveのタブ(表.月の表)} に既に在る（上書きしない）",
                            "済み": True})
            continue
        行 = {k: "" for k in h}
        行.update(状態.評価する({}))
        行.update({"顧客ID": c, "会社": 一覧[c]["会社"], "組": 一覧[c]["組"], "支給年月": ym, "回": 回,
                  "対象年月": x["対象年月"], "止まり": x["止まり"], "止まりの訳": x["止まりの訳"], "更新日": _日(今日)})
        for i, d in x["日"].items():
            if i is not None:
                行[段[i]] = d
        足す.append(行)
    return {"足す": 足す, "当てない": 当てない}


鍵の列 = ("顧客ID", "支給年月", "回")


def 在る鍵(今の月の表) -> set[tuple]:
    """今の 月の表 に在る行の (顧客ID, 支給年月, 回)。見出しの名で鍵の 3 列だけを引く（型の列が全部揃うかは問わない）。
    移す前の Drive は 月の表 に今の型の列がまだ足りない＝列を足すのは部品 マスタのタブと列 の役目で、
    ここは上書きしない行を知るだけ（型の全部の列を求めて読むと、列を足す移しの手前で止まる）。鍵の列が無ければ 止める。"""
    格子 = [list(r) for r in (今の月の表 or [])]
    if not 格子:
        return set()
    h = [str(c).strip() for c in 格子[0]]
    無い = [k for k in 鍵の列 if k not in h]
    if 無い:
        raise 止める(f"{表.Driveのタブ(表.月の表)} に鍵の列 {無い} が無い（先に 移しを当てる の --Driveの版を書く で型の列を足す）")
    i = [h.index(k) for k in 鍵の列]
    return {tuple(str(r[j]).strip() if j < len(r) else "" for j in i) for r in 格子[1:] if any(str(c).strip() for c in r)}


def 印(案: dict) -> str:
    字 = json.dumps(案["足す"], ensure_ascii=False, sort_keys=True)
    return hashlib.sha256(字.encode("utf-8")).hexdigest()[:16]


def _読む(口, シートid: str, タブ: str, タブたち: list[str]):
    return 口.表を読む(シートid, drive口.範囲(タブ)) if タブ in タブたち else None


def _表たちを読む(口, 物: dict):
    """移す元（前のタブ・出した物）・会社の一覧（管理表「会社」）・今の 月の表 を読む 1 か所（移す と 照らす が使う）。"""
    sid = 物[型の口.Driveの名("管理表")]
    タブたち = 口.タブを並べる(sid)
    格子たち = {t: _読む(口, sid, t, タブたち) for t in (*前のタブ.values(), 表.Driveのタブ("出した物"))}
    会社のタブ = 型の口.タブの名("管理表", "会社")
    if 会社のタブ not in タブたち:
        raise 止める(f"{型の口.Driveの名('管理表')} にタブ「{会社のタブ}」が無い（先に 道具/移し/事務所の設定.py を当てる）")
    一覧 = 口.表を読む(sid, drive口.範囲(会社のタブ))
    return 格子たち, 一覧, _読む(口, sid, 表.Driveのタブ(表.月の表), タブたち), タブたち


def 照らす(場) -> None:
    """移しの点検の部品の口（道具/移しの点検.py 部品の順の 3 番目）。前の形のタブ（1_月の状況・2_賞与の状況・7_段）に
    月の表 へまだ移していない行が残れば、会社ごとに「前の形の月の行が残る」を誤りに出し、移せない行（会社の一覧に無い
    顧客ID・支給月が読めない）も誤りに出す。読みと案は _表たちを読む／組む の 1 か所を使う（写さない）。規則は渡さない
    （顧客ごとの扱いはこの命令へ規則の JSON で渡す）。当てるのはこの命令（--当てる --印）だけ＝_当て を付けない。
    管理表・管理表の「会社」のタブ・前のタブの無い事務所は何もしない（その有無はほかの照らしが見る）。"""
    r = 場.結果
    事務所 = 場.点.事務所
    if 型の口.Driveの名("管理表") not in 場.物:
        return
    try:
        格子たち, 一覧, 今の月の表, _ = _表たちを読む(場.口, 場.物)
    except 止める:
        return  # 管理表に「会社」のタブがまだ無い＝先に 事務所の設定 の移し（部品の順の 1 番目が見る）
    if not any(格子たち.get(t) for t in 前のタブ.values()):
        return
    try:
        案 = 組む(格子たち, 一覧, None, 今の月の表, "")
    except 止める as e:
        r.誤り(事務所, "月の表の移しが当てない", str(e))
        return
    数: dict[str, int] = {}
    for x in 案["足す"]:
        数[x["顧客ID"]] = 数.get(x["顧客ID"], 0) + 1
    for c, n in 数.items():
        r.誤り(c, "前の形の月の行が残る",
               f"{n} 行・道具/移し/月の表.py --規則の日 <日>（9_履歴/{規則の頭}<日>.json）で {表.Driveのタブ(表.月の表)} へ移す（既定は乾いた回し）")
    for x in 案["当てない"]:
        if x.get("済み"):  # 移し済み・対象外は直す物でない（訳の字で見分けない）
            continue
        r.誤り(x["顧客ID"] or 事務所, "月の表の移しが当てない", f"{x['支給年月']} {x['回']}: {x['訳']}")


def 規則を読む(口, 根id: str, 日: str) -> tuple[dict, str]:
    """事務所の根/9_履歴/月の表の規則_<日>.json を読む → (規則, file の名)。無い・JSON でない・形が辞書でなければ 止める。"""
    日 = str(日 or "").strip()
    if not 日 or "/" in 日:
        raise 止める("--規則の日 は 9_履歴/月の表の規則_<日>.json の <日> だけを渡す")
    履歴 = 口.名で引く(根id, 型の口.名("履歴"))
    if 履歴 is None:
        raise 止める(f"事務所の根 に {型の口.名('履歴')} が無い（規則を置いてから回す）")
    名 = f"{規則の頭}{日}" + ("" if 日.endswith(".json") else ".json")
    f = 口.名で引く(履歴["id"], 名)
    if f is None:
        raise 止める(f"{型の口.名('履歴')}/{名} が無い")
    try:
        規則 = json.loads(口.ファイルを読む(f["id"]).decode("utf-8"))
    except (ValueError, UnicodeDecodeError):
        raise 止める(f"{型の口.名('履歴')}/{名} が JSON として読めない") from None
    if not isinstance(規則, dict):
        raise 止める(f"{型の口.名('履歴')}/{名} の中身が {{…}} の形でない")
    return 規則, 名


def 移す(口, 根id: str, 規則: dict | None, *, 当てる: bool = False, 印: str | None = None,
       今: datetime | None = None, 規則の名: str | None = None) -> dict:
    """読む→組む→（当てる時だけ）控える→月の表 へ足す→9_履歴 へ記録。返り: {乾いた回し, 印, 足す, 当てない, 控え, 記録}。"""
    今 = 今 or datetime.now(日本)
    物 = 置き場の口.事務所の物(口, 根id)
    名 = 型の口.Driveの名("管理表")
    if 名 not in 物:
        raise 止める(f"事務所の根 に「{名}」が無い")
    sid = 物[名]
    格子たち, 一覧, 今の月の表, タブたち = _表たちを読む(口, 物)
    月のタブ = 表.Driveのタブ(表.月の表)
    案 = 組む(格子たち, 一覧, 規則, 今の月の表, 今.strftime("%Y%m%d"))
    今の印 = globals()["印"](案)
    out = {"乾いた回し": not 当てる, "印": 今の印, **案, "控え": None, "記録": None}
    if not 当てる:
        return out
    if 印 is None or 印 != 今の印:
        raise 止める("印が違う（乾いた回しの後に案が変わった・または --印 が無い）。乾いた回しから回し直す")
    今の見出し = None
    if 月のタブ in タブたち and any(str(c).strip() for c in ((今の月の表 or [[]])[0] or [])):
        try:   # 足す行は型の全部の列を持つ＝在るタブに型の列が欠ければ書かない（読むだけの 組む は鍵の列だけで回る）
            今の見出し = 表.今の見出し(表.月の表, 今の月の表 or [])
        except 表.拒む as e:
            raise 止める(f"{e}（先に 移しを当てる の --Driveの版を書く で型の列を足してから移す）") from None
    if not 案["足す"]:
        return out
    out["控え"] = 置き場の口.事務所の物を控える(口, 根id, 名, 今)
    h = 表.見出し(表.月の表)
    読んだ = 今の月の表 or []
    書く, 前の値 = [], []   # 月の表 のタブへ 1 回で書く（書く前の値の照らしと読み返しは束ごとに 1 回）
    if 今の見出し is None:   # タブが無い・見出しの無い空のタブ＝型の見出しを書いてから足す
        if 月のタブ not in タブたち:
            口.タブを足す(sid, [月のタブ])
        書く.append((drive口.範囲(月のタブ, "A1"), [h]))
        前の値.append(読んだ[:1])
    else:
        h = 今の見出し   # 在るタブへは今の見出しの並びで足す（型の並びで足すと事務所が並べ替えた列へずれて入る）
    n = max(len(読んだ), 1) + 1   # 足す行は読んだ最後の行の次（見出しだけ・空のタブは 2 行目）
    足す = [[r.get(k, "") for k in h] for r in 案["足す"]]
    書く.append((drive口.範囲(月のタブ, f"A{n}"), 足す))
    前の値.append([])
    行の数, 列の数 = 口.格子を読む(sid).get(月のタブ, drive口.新しいタブの格子)
    if len(h) > 列の数 or n + len(足す) - 1 > 行の数:
        口.格子を広げる(sid, 月のタブ, max(行の数, n + len(足す) - 1), max(列の数, len(h)))
    口.表へまとめて書く(sid, _終わりまで(書く), 前の値=前の値)
    記録 = {"いつ": 今.isoformat(), "命令": "道具/移し/月の表.py", "印": 今の印, "控え": out["控え"], "規則": 規則の名,
          "足した数": len(案["足す"]), "顧客ID": sorted({r["顧客ID"] for r in 案["足す"]}), "当てない": 案["当てない"]}
    履歴 = 型の口.名("履歴")
    在る = 口.名で引く(根id, 履歴)
    親 = 在る["id"] if 在る else 口.フォルダを作る(根id, 履歴)
    out["記録"] = f"{記録の頭}{今:%Y-%m-%d_%H%M%S}.json"
    口.ファイルを置く(親, out["記録"], json.dumps(記録, ensure_ascii=False, indent=1).encode("utf-8"), "application/json")
    return out


def main(argv=None, *, 口=None, 今: datetime | None = None) -> int:
    p = 口の引数.引数の読み(description="前の形の管理表を 月の表 へ移す（既定は乾いた回し）")
    p.add_argument("--根", default=None)
    p.add_argument("--規則の日", default=None, help="事務所の Drive の 9_履歴/月の表の規則_<日>.json の <日>（顧客ごとの扱い）")
    p.add_argument("--当てる", action="store_true")
    p.add_argument("--印", default=None)
    p.add_argument("--代理の人の変数名")
    a = p.parse_args(argv)
    try:
        if not a.規則の日:
            raise 止める("月の表の規則が無い＝--規則の日 <日> で事務所の 9_履歴/月の表の規則_<日>.json を渡す"
                       "（顧客ごとの扱いが無い事務所も {} の file を置く・空の規則を仮に当てて回さない）")
        根id = 置き場の口.根を受け取る(a.根)
        口 = drive口.移しを開く(口 or drive口.開く(代理の人の変数名=a.代理の人の変数名), "道具/移し/月の表.py")
        規則, 規則の名 = 規則を読む(口, 根id, a.規則の日)
        out = 移す(口, 根id, 規則, 当てる=a.当てる, 印=a.印, 今=今, 規則の名=規則の名)
        out["規則"] = 規則の名
    except 止める as e:
        print(f"止めた: {e}", file=sys.stderr)
        return 3
    except Exception as e:  # noqa: BLE001 — 型の名と訳だけ（id を出さない）
        print(f"読めない: {type(e).__name__}: {e}", file=sys.stderr)
        return 2
    print(json.dumps(out, ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
