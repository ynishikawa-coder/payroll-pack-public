"""支払の期間・支給日・会社の暦（所定日数）。祝日は 法の表/祝日.json（1 年 1 行・値 {"日": {日付: 名}}）を引く口（引く口.py）から引く。

- 期間: `支払.締め日`（1〜28・末。読みの正本は `日の字を照らす`）と `支払.支給の月`（当月・翌月・翌々月）と支給月から、締めた期間の始めと終わりを出す。
- 支給日: `支払.支給日`（1〜28・末）。`支払.支給日が休日`（前倒し・後ろ倒し）で土日・祝日を避ける。
- 会社の暦: マスタは §8.1 で分けた項目（`時間.暦の形`・`時間.休みの曜日`・`時間.祝日の扱い`）と タブ 会社の休み の行で書く。
  段の解決が `暦を組む` で内の形 {"休みの曜日": ["土", "日"], "祝日": "休み"|"出勤", "会社の休み": ["YYYY-MM-DD", …]} か
  {"シフト": "勤務した日"} に組み、内の鍵 `時間.暦`（その人の段）・`時間.会社の暦`（会社の段）に置く。無ければ数えない
  （読む側の 支給控除._暦が無い がその人を止める＝黙って土日祝にしない）。
"""
from __future__ import annotations

import calendar
from datetime import date, timedelta

from 芯 import 設定, 支給月の字

from . import 引く口 as 口

曜日 = "月火水木金土日"
祝日の扱い = ("休み", "出勤")   # 内の暦 の 祝日 の語（マスタの 時間.祝日の扱い の選べる値と同じ並び）
シフトの語 = "勤務した日"   # 内の暦 の {"シフト": "勤務した日"}＝勤務した日が所定の日（正本はここ）
暦の形の語 = ("曜日で決める", "シフト")   # 時間.暦の形 の選べる値（並びの正本は 芯/設定の表.json。下の assert で照らす）


def 休みの曜日を読む(x) -> list[str] | None:
    """`時間.休みの曜日` の字（例 `土日`・`日`・`無い`）→ 曜日 1 字の並び。読めない字は None（見当で埋めない）。"""
    from 芯.字 import そろえる
    if isinstance(x, list):
        x = "".join(str(w) for w in x)
    if not isinstance(x, str):
        return None
    s = そろえる(x, 大小も=False).replace("・", "").replace("、", "").replace(",", "").replace(" ", "")
    if 設定.無いか(s):
        return []
    if not s or any(w not in 曜日 for w in s) or len(set(s)) != len(s):
        return None
    return [w for w in 曜日 if w in s]


def 暦を組む(形, 休みの曜日, 祝日, 会社の休み) -> dict | None:
    """§8.1 で分けた項目と 会社の休み の日付の並び → 内の暦（`暦を読む` の形）。形が空なら None（暦が無い）。
    シフト: ほかの項目は読まない（空であることの照らしは 月次/検品 の中身の検品）。曜日で決める: 休みの曜日・祝日の扱い が要る
    ＝読めなければ ValueError（見当で埋めない。段の解決がその人を止めて聞く）。"""
    from 芯.字 import 空
    if 空(形):
        return None
    if 形 == 暦の形の語[1]:
        return {"シフト": シフトの語}
    if 形 != 暦の形の語[0]:
        raise ValueError(f"時間.暦の形「{形}」は {'・'.join(暦の形の語)} の外")
    曜 = 休みの曜日を読む(休みの曜日) if not 空(休みの曜日) else None
    if 曜 is None:
        raise ValueError(f"時間.休みの曜日「{休みの曜日 or ''}」が 曜日の字（例 土日・無い）で読めない（時間.暦の形 が {形}）")
    if 祝日 not in 祝日の扱い:
        raise ValueError(f"時間.祝日の扱い「{祝日 or ''}」は {'・'.join(祝日の扱い)} の外（時間.暦の形 が {形}）")
    return {"休みの曜日": 曜, "祝日": 祝日, "会社の休み": sorted({str(d) for d in 会社の休み or []})}


def 暦を読む(x):
    """`時間.暦` の値 → そのまま（芯の読む形）。形の外は None（芯/設定 の 時間.暦 の読み手＝段の解決と書き戻しが同じ関数で照らす）。
    {祝日: 祝日の扱い, 休みの曜日: [曜日 1 字…], 会社の休み: [...]}（祝日 は必ず・ほかは鍵の部分）か、{"シフト": シフトの語} だけ。
    祝日 の鍵の無い暦は既定で埋めず None（形の外＝段の解決がその人を止めて聞く）。"""
    if not (isinstance(x, dict) and set(x) <= {"休みの曜日", "祝日", "会社の休み", "シフト"}):
        return None
    if "シフト" in x:   # シフトの型: 決まった休みの曜日が無く、勤務した日が所定の日（ほかの鍵と混ぜない）
        return x if set(x) == {"シフト"} and x["シフト"] == シフトの語 else None
    曜 = x.get("休みの曜日", [])
    if not (isinstance(曜, list) and all(isinstance(w, str) and len(w) == 1 and w in 曜日 for w in 曜)):
        return None
    if x.get("祝日") not in 祝日の扱い or not isinstance(x.get("会社の休み", []), list):
        return None
    return x
assert "時間.暦の形" in 設定.要る人だけ   # 印の読み口は 芯/設定 の 1 か所
assert tuple(設定.選べる値("時間.暦の形")) == 暦の形の語, "芯/設定の表.json の 時間.暦の形 の並びと 芯/暦.暦の形の語 が違う"
assert tuple(設定.選べる値("時間.祝日の扱い")) == 祝日の扱い, "芯/設定の表.json の 時間.祝日の扱い の並びと 芯/暦.祝日の扱い が違う"


def 月を足す(年: int, 月: int, n: int) -> tuple[int, int]:
    k = 年 * 12 + (月 - 1) + n
    return k // 12, k % 12 + 1


def 日に月を足す(d: date, n: int, 無い日は末: bool = True) -> date | None:
    """d の n か月後の同じ日。その月にその日が無ければ 月末（無い日は末）か None。"""
    y, m = 月を足す(d.year, d.month, n)
    末 = calendar.monthrange(y, m)[1]
    if d.day > 末 and not 無い日は末:
        return None
    return date(y, m, min(d.day, 末))


月末の字 = frozenset({"末", "末日", "月末", "31"})   # 月の終わりを意味する決まった形（そろえた字）。正本はここ 1 か所
日の字の選べる値 = "1〜28・末（月の終わりの日は 末 とだけ書く）"


def 日の字を照らす(v) -> tuple[str | None, str]:
    """`支払.締め日`・`支払.支給日` の字の照らしの正本（芯/設定・芯/集計・芯/計算・初期設定 の全部がここを呼ぶ＝写しを持たない）。
    返す物: 通る時 ("1"〜"28" か "末", "")／空は (None, "")＝無い／外れは (None, 訳)＝訳は空でない字。例外は投げない。
    全角・空白・頭の 0（`05`）はならす。`月末の字` は "末" にそろえる。ほかの言い方（`20日`・`30` など）の読み替えは LLM（外れで返す）。"""
    from 芯.字 import そろえる, 空
    if 空(v) or isinstance(v, bool):
        return (None, "") if 空(v) else (None, f"日「{v}」は {日の字の選べる値} の外")
    s = str(v) if isinstance(v, int) else そろえる(v, 大小も=False)
    if s in 月末の字:
        return "末", ""
    if s.isdigit() and 1 <= int(s) <= 28:
        return str(int(s)), ""
    return None, f"日「{v}」は {日の字の選べる値} の外"


def 日にする(年: int, 月: int, 日) -> date:
    """日の字（`日の字を照らす` で読む）→ その月の日。外れ・空は ValueError（芯の中の守り＝読めない日で期間を出さない）。"""
    x, 訳 = 日の字を照らす(日)
    if x is None:
        raise ValueError(訳 or f"日が空（{日の字の選べる値}）")
    return date(年, 月, calendar.monthrange(年, 月)[1] if x == "末" else int(x))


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


def 祝日(年: int, 置き場=None) -> tuple[set[date], str]:
    """その年の祝日と出所。表が無い・欠け・前の年の値で代えた物は 口.欠け を投げる（代えて数えない＝呼ぶ側がその人を止める）。"""
    r = 口.引く("祝日", f"{年}-01-01", 置き場=置き場)
    return {date.fromisoformat(str(d)) for d in r.値["日"]}, r.出所


def 休みか(d: date, 暦: dict, 祝日たち: set[date]) -> bool:
    """暦は 暦を読む で照らした物（シフトでない暦は 祝日 の鍵を持つ）。祝日 の鍵の無い暦は既定で埋めず ValueError。"""
    if 曜日[d.weekday()] in (暦.get("休みの曜日") or []):
        return True
    if "シフト" not in 暦 and "祝日" not in 暦:
        raise ValueError("時間.暦 に 祝日 の鍵が無い（休み・出勤 を既定で埋めない。暦を読む で照らした暦を渡す）")
    if 暦.get("祝日") == 祝日の扱い[0] and d in 祝日たち:
        return True
    return d.isoformat() in {str(x) for x in 暦.get("会社の休み") or []}


def 所定日数(始め: date, 終わり: date, 暦: dict | None, 置き場=None) -> tuple[int, list[str]]:
    """始め〜終わり（両端を含む）の会社の暦の所定日数と出所。暦が無ければ数えない（読む側の 支給控除._暦が無い がその人を止める）。
    祝日の表が引けない年があれば 口.欠け を投げる（呼ぶ側がその人を止める）。"""
    if not 暦:
        raise ValueError("時間.暦 が無い（所定日数を数えない。読む側の 支給控除._暦が無い で止める人）")
    祝, 出所 = set(), []
    for y in range(始め.year, 終わり.year + 1):
        s, o = 祝日(y, 置き場)
        祝 |= s
        出所.append(o)
    n, d = 0, 始め
    while d <= 終わり:
        n += not 休みか(d, 暦, 祝)
        d += timedelta(days=1)
    return n, 出所


def 支給日(支給月: str, 日, 休日の時: str = "前倒し", 置き場=None) -> date:
    """支給日（土日・祝日なら前倒し・後ろ倒し）。祝日が引けなければ 口.欠け を投げる（呼ぶ側がその人を止める）。"""
    y, m = 支給月を読む(支給月)
    d = 日にする(y, m, 日)
    祝 = 祝日(y, 置き場)[0]
    step = timedelta(days=-1 if 休日の時 != "後ろ倒し" else 1)
    while d.weekday() >= 5 or d in 祝:
        d += step
    return d
