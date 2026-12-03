"""日の場面: 勤怠の日に起きる場面（休憩を書いていない日など）と、その場面の日にだけ数えが分かれる決まりを、1 か所で引く部品。

決まり→場面の正本は `初期設定/型ごとの網.json` の `日の場面`（ここは写さない）。ここが持つのは場面ごとの見つけ方（表 A・B の
どの日がその場面か）だけ。月次（返す `起きた場面`）と設問（`初期設定/設問.py` の `_今月に当たるか`）がこの部品を呼ぶ:
  設問は、場面に結んだ決まりの種を、その場面が今月に起きた時だけ今月に当てる。
表 A・B が渡されない・読めない時は「分からない」（None）を返す＝呼ぶ側は今までどおり会社の全員で見る（守りを残す）。
"""
from __future__ import annotations

import json
import sys
from datetime import date
from functools import lru_cache
from pathlib import Path

_根 = Path(__file__).resolve().parent.parent
if str(_根) not in sys.path:
    sys.path.insert(0, str(_根))

from 芯.集計.日 import 休憩の出し方で数える日  # noqa: E402  (場面の日の線の正本は芯の数え方＝ここに写さない)
from 芯.集計.形 import 分, 整数, 形の誤り, 区間の差, 長さ, 決まり as _決まり, 日の所定の時刻, 時給の人か  # noqa: E402
from 芯.字 import 会社の照らし字 as _社字  # noqa: E402  (会社の照らしの正本)

_網 = Path(__file__).resolve().parent / "型ごとの網.json"


def _字(v) -> str:
    return "" if v is None else str(v).strip()


def _休憩を書いていない日(日の行: dict | None, 区間たち: list[dict], *, 決=None) -> bool:
    """芯（芯/集計/日.py）が休憩を 時間.休憩の出し方 で数える日＝芯の 休憩の出し方で数える日 をそのまま当てる（組が 1 つでも当たる）。"""
    種別 = [_字(b.get("区間の種別")) for b in 区間たち]
    無い休憩 = _字((日の行 or {}).get("時刻の無い休憩"))
    return 休憩の出し方で数える日([k for k in 種別 if k == "労働"], [k for k in 種別 if k == "休憩"], 無い休憩 or None)


def _確かめた区間(日の行, 区間たち):
    """観測した区間だけを読む。所定で埋めた時刻・抜け・重なりは未観測と区別できないので None。"""
    if not 日の行 or _字(日の行.get("読み取りの確かめ")) != "確認済":
        return None
    if _字(日の行.get("日の種類")) not in ("勤務", "休日勤務"):
        return ({"労働": [], "休憩": [], "外出": []} if not 区間たち and
                _字(日の行.get("日の種類")) in ("休暇", "欠勤", "休日", "休職", "休業") else None)
    out = {"労働": [], "休憩": [], "外出": []}
    try:
        for b in 区間たち:
            種 = _字(b.get("区間の種別"))
            if 種 not in out or _字(b.get("時刻の出所")) == "所定で埋めた":
                return None
            s, e = 分(b.get("始め")), 分(b.get("終わり"))
            if s is None or e is None or not (0 <= s <= e < 2880) or (s == e and 種 != "労働"):
                return None
            out[種].append((s, e))
    except (形の誤り, TypeError, AttributeError):
        return None
    for xs in out.values():
        xs.sort()
        if any(s2 < e1 for (_, e1), (s2, _) in zip(xs, xs[1:])):
            return None
    if any(not any(a <= s < e <= b for a, b in out["労働"]) for s, e in out["休憩"] + out["外出"]):
        return None
    if any(max(a, s) < min(b, e) for a, b in out["休憩"] for s, e in out["外出"]):
        return None
    return out


def _土曜に6時間を超える日(日の行, 区間たち, *, 決=None) -> bool | None:
    """確かめた時間でだけ境界を見る。未確定の休憩を仮に引いて「未発生」にしない。"""
    try:
        if date.fromisoformat(_字((日の行 or {}).get("日付"))).weekday() != 5:
            return False
    except (ValueError, TypeError):
        return None
    区 = _確かめた区間(日の行, 区間たち)
    if 区 is None:
        return None
    if _字(日の行.get("日の種類")) not in ("勤務", "休日勤務"):
        return False
    try:
        無い時刻 = 整数(日の行.get("時刻の無い労働時間"))
        無い休憩 = 整数(日の行.get("時刻の無い休憩"))
    except (形の誤り, TypeError):
        return None
    if any(x is not None and x < 0 for x in (無い時刻, 無い休憩)):
        return None
    if 区["労働"]:
        if 無い時刻 is not None:
            return None  # 区間と時刻の無い長さのどちらを使うかを推さない
        分数 = 長さ(区間の差(区["労働"], 区["休憩"] + 区["外出"]))
    elif 無い時刻 is not None:
        分数 = 無い時刻
    else:
        return None
    if 無い休憩 is not None:
        if 無い休憩 > 分数:
            return None
        分数 -= 無い休憩
    elif not 区["休憩"] and 分数 > 360:
        return None  # 引く休憩の有無が分からず、6 時間の境界が確定していない
    return 分数 > 360


def _外出して戻った日(日の行, 区間たち, *, 決=None) -> bool | None:
    """外出と戻り後の勤務を観測した日。二つの勤務区間の空きを外出と決めない。"""
    区 = _確かめた区間(日の行, 区間たち)
    if 区 is None:
        return None
    if _字(日の行.get("日の種類")) not in ("勤務", "休日勤務"):
        return False
    if any(a <= s < e < b for s, e in 区["外出"] for a, b in 区["労働"]):
        return True
    if not 区["労働"]:
        return None  # 月の時間・長さだけから外出の有無は分からない
    if any(e1 < s2 for (_, e1), (s2, _) in zip(区["労働"], 区["労働"][1:])):
        return None
    return False


def _遅れた出勤の日(日の行, 区間たち, *, 決=None) -> bool | None:
    """時給者の確定した出勤をその日の所定と比較する。回答の印で発生そのものを消さない。"""
    決 = 決 or _決まり()
    時給 = 時給の人か(決)
    if 時給 is False:
        return False
    区 = _確かめた区間(日の行, 区間たち)
    if 区 is None:
        return None
    if _字(日の行.get("日の種類")) != "勤務":
        return False
    単位 = _字(日の行.get("休暇の単位"))
    if 単位 in ("午前半休", "午後半休", "時間"):
        return False
    if 単位 or _字(日の行.get("休暇の種類")) or not 区["労働"]:
        return None
    if any(_字(b.get("時刻の出所")) not in ("打刻", "手書き", "申請で直した") for b in 区間たち
           if _字(b.get("区間の種別")) == "労働"):
        return None
    try:
        始業 = 日の所定の時刻(日の行, 決, "時間.所定の始業")
    except (形の誤り, ValueError, TypeError, KeyError):
        return None
    if 始業 is None:
        return None
    return 時給 if min(s for s, _ in 区["労働"]) > 始業 else False


# 場面ごとの見つけ方（場面の名と決まりは 型ごとの網.json の 日の場面 が正本）
_見つけ方 = {"休憩を書いていない日": _休憩を書いていない日,
          "土曜に6時間を超える日": _土曜に6時間を超える日,
          "外出して戻った日": _外出して戻った日,
          "遅れた出勤の日": _遅れた出勤の日}


@lru_cache(maxsize=1)
def 場面たち() -> dict[str, frozenset]:
    """{場面: 決まりの名たち}（型ごとの網.json の 日の場面）。見つけ方の無い場面・場面の無い見つけ方は止める（黙って当てない）。"""
    d = json.loads(_網.read_text(encoding="utf-8")).get("日の場面") or {}
    out = {k: frozenset(v.get("決まり") or ()) for k, v in d.items() if k != "説明"}
    if set(out) != set(_見つけ方):
        raise RuntimeError(f"日の場面の名が 型ごとの網.json（{sorted(out)}）と見つけ方（{sorted(_見つけ方)}）で違う")
    return out


def 決まりの場面(名たち) -> set[str]:
    """決まりの名たち のどれかが結ばれた場面。"""
    名たち = set(名たち)
    return {k for k, v in 場面たち().items() if v & 名たち}


def 日の判定(表A, 表B, 会社名: str | None = None, *, 対象日=(), 決まり=None) -> list[dict] | None:
    """場面・NO・日付ごとの 当たる=True/False/None。対象日=(NO,日付) の未観測日も None で残す。

    返りは JSON にできる並び。表を読めない、誰の日も観測していない時は None。
    日が無いことを休日・勤務なしと推さない。対象日を省けば実際に渡された日だけを判定する。
    """
    if 表A is None or 表B is None:
        return None
    try:
        A, 重なる = {}, set()
        for a in 表A:
            if 会社名 is None or _社字(a.get("会社")) in ("", _社字(会社名)):
                k = (_字(a["NO"]), _字(a["日付"]))
                if not all(k):
                    return None
                if k in A:
                    重なる.add(k)
                A[k] = a
        区間: dict[tuple, list] = {}
        for b in 表B:
            if 会社名 is None or _社字(b.get("会社")) in ("", _社字(会社名)):
                k = (_字(b["NO"]), _字(b["日付"]))
                if not all(k):
                    return None
                区間.setdefault(k, []).append(b)
        日たち = set(A) | set(区間) | {(_字(NO), _字(d)) for NO, d in 対象日}
        if any(not all(k) for k in 日たち):
            return None
    except (KeyError, TypeError, AttributeError, ValueError):
        return None
    if not 日たち:
        return None
    def 決(NO, d):
        会社 = (A.get((NO, d)) or {}).get("会社") or 会社名
        xs = [v for (c, n), v in (決まり or {}).items() if _字(n) == NO and _社字(c) == _社字(会社)]
        return _決まり(xs[0] if len(xs) == 1 else {})
    def 当たり(場面, f, NO, d):
        if (NO, d) in 重なる:
            return None
        if (NO, d) not in A:
            # 時給者の問いは、記録の有無にかかわらず既知の非時給者に当てない。
            return False if 場面 == "遅れた出勤の日" and 時給の人か(決(NO, d)) is False else None
        return f(A[(NO, d)], 区間.get((NO, d), []), 決=決(NO, d))
    return [{"場面": 場面, "NO": NO, "日付": d,
             "当たる": 当たり(場面, f, NO, d)}
            for 場面, f in _見つけ方.items() for NO, d in sorted(日たち)]


def 当たる人(表A, 表B, 会社名: str | None = None, *, 決まり=None) -> dict[str, set[str]] | None:
    """従来の人の集合。未観測を空集合にしない。部分ごとの三値は 日の判定 を使う。"""
    日 = 日の判定(表A, 表B, 会社名, 決まり=決まり)
    if 日 is None or any(d["当たる"] is None for d in 日):
        return None
    return {k: {d["NO"] for d in 日 if d["場面"] == k and d["当たる"] is True} for k in _見つけ方}


def 起きた場面(表A, 表B, 会社名: str | None = None, *, 決まり=None) -> list[str] | None:
    """今月に起きた場面の名（当たる人が 1 人でも居る場面）。分からない時は None。"""
    人 = 当たる人(表A, 表B, 会社名, 決まり=決まり)
    return None if 人 is None else sorted(k for k, v in 人.items() if v)
