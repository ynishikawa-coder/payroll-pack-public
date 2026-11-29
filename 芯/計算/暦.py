"""支払の期間・支給日・会社の暦（所定日数）。祝日は 法の表/祝日.json（1 年 1 行・値 {"日": {日付: 名}}）を引く口（引く口.py）から引く。

- 期間: `支払.締め日`（1〜28・末）と `支払.支給の月`（当月・翌月・翌々月）と支給月から、締めた期間の始めと終わりを出す。
- 支給日: `支払.支給日`（1〜28・末）。`支払.支給日が休日`（前倒し・後ろ倒し）で土日・祝日を避ける。
- 会社の暦: `時間.暦` = {"休みの曜日": ["土", "日"], "祝日": "休み"|"出勤", "会社の休み": ["YYYY-MM-DD", …]}。無ければ 土日祝が休みで数える（見当。仮と問いは 要る値 の `暦が要るか` と入口の文脈が出す＝黙って決めない）。
"""
from __future__ import annotations

import calendar
import copy
from datetime import date, timedelta

from 芯 import 設定, 支給月の字

from . import 引く口 as 口

曜日 = "月火水木金土日"
祝日の扱い = ("休み", "出勤")   # 時間.暦 の 祝日 の選べる値（正本はここ。初期設定/段の解決.py が引いて照らす）
シフトの語 = "勤務した日"   # 時間.暦 の {"シフト": "勤務した日"}＝勤務した日が所定の日（正本はここ）
既定の暦 = copy.deepcopy(設定.表()["時間.暦"]["見当"])   # 暦が無い時の見当（正本は 芯/設定の表.json。要る人だけ＝仮と問いは 要る値 と入口の文脈が出す）


def 暦を読む(x):
    """`時間.暦` の値 → そのまま（芯の読む形）。形の外は None（芯/設定 の 時間.暦 の読み手＝段の解決と書き戻しが同じ関数で照らす）。
    {休みの曜日: [曜日 1 字…], 祝日: 祝日の扱い, 会社の休み: [...]} の鍵の部分か、{"シフト": シフトの語} だけ。"""
    if not (isinstance(x, dict) and set(x) <= {"休みの曜日", "祝日", "会社の休み", "シフト"}):
        return None
    if "シフト" in x:   # シフトの型: 決まった休みの曜日が無く、勤務した日が所定の日（ほかの鍵と混ぜない）
        return x if set(x) == {"シフト"} and x["シフト"] == シフトの語 else None
    曜 = x.get("休みの曜日", [])
    if not (isinstance(曜, list) and all(isinstance(w, str) and len(w) == 1 and w in 曜日 for w in 曜)):
        return None
    if x.get("祝日", 既定の暦["祝日"]) not in 祝日の扱い or not isinstance(x.get("会社の休み", []), list):
        return None
    return x
assert 設定.表()["時間.暦"].get("要る人だけ") and 既定の暦["祝日"] in 祝日の扱い


def 月を足す(年: int, 月: int, n: int) -> tuple[int, int]:
    k = 年 * 12 + (月 - 1) + n
    return k // 12, k % 12 + 1


def 日にする(年: int, 月: int, 日) -> date:
    末 = calendar.monthrange(年, 月)[1]
    if str(日).strip() == "末":
        return date(年, 月, 末)
    d = int(str(日).strip())
    if not 1 <= d <= 28:
        raise ValueError(f"日「{日}」は 1〜28・末 の外")
    return date(年, 月, d)


def 支給月を読む(支給月: str) -> tuple[int, int]:
    """パックの中の支給月の字 `YYYY-MM`（賞与は `YYYY-MM-賞与`）→ (年, 月)。読み方は正本 芯/支給月の字.py。ほかの字は止める。"""
    s = str(支給月).removesuffix("-賞与")
    if not 支給月の字.その形か(s, "中"):
        raise ValueError(f"支給月 {支給月!r} は YYYY-MM か YYYY-MM-賞与 でない")
    return 支給月の字.読む(s)


def 期間(支給月: str, 締め日, 支給の月) -> tuple[date, date]:
    ずれ = 設定.支給の月のずれ()   # 正本は 芯/設定の表.json の 月のずれ（ここに写さない）
    if 支給の月 not in ずれ:
        raise ValueError(f"支払.支給の月「{支給の月}」は {'・'.join(ずれ)} の外")
    y, m = 月を足す(*支給月を読む(支給月), -ずれ[支給の月])
    終わり = 日にする(y, m, 締め日)
    py, pm = 月を足す(y, m, -1)
    始め = 日にする(py, pm, 締め日) + timedelta(days=1)
    return 始め, 終わり


def 祝日(年: int, 置き場=None) -> tuple[set[date], str, bool]:
    """その年の祝日（と出所・仮か）。表が無い・欠けは 口.欠け を投げる。"""
    r = 口.引く("祝日", f"{年}-01-01", 置き場=置き場)
    return {date.fromisoformat(str(d)) for d in r.値["日"]}, r.出所, r.仮


def 休みか(d: date, 暦: dict, 祝日たち: set[date]) -> bool:
    if 曜日[d.weekday()] in (暦.get("休みの曜日") or []):
        return True
    if 暦.get("祝日", 既定の暦["祝日"]) == 祝日の扱い[0] and d in 祝日たち:
        return True
    return d.isoformat() in {str(x) for x in 暦.get("会社の休み") or []}


def 所定日数(始め: date, 終わり: date, 暦: dict | None, 置き場=None) -> tuple[int, list[str], bool]:
    """始め〜終わり（両端を含む）の会社の暦の所定日数・出所・仮か。"""
    暦 = 暦 or 既定の暦
    祝, 出所, 仮 = set(), [], False
    for y in range(始め.year, 終わり.year + 1):
        s, o, k = 祝日(y, 置き場)
        祝 |= s
        出所.append(o)
        仮 |= k
    n, d = 0, 始め
    while d <= 終わり:
        n += not 休みか(d, 暦, 祝)
        d += timedelta(days=1)
    return n, 出所, 仮


def 支給日(支給月: str, 日, 休日の時: str = "前倒し", 置き場=None) -> date:
    """支給日（土日・祝日なら前倒し・後ろ倒し）。祝日が引けなければ 口.欠け を投げる（呼ぶ側が仮にする）。"""
    y, m = 支給月を読む(支給月)
    d = 日にする(y, m, 日)
    祝 = 祝日(y, 置き場)[0]
    step = timedelta(days=-1 if 休日の時 != "後ろ倒し" else 1)
    while d.weekday() >= 5 or d in 祝:
        d += step
    return d
