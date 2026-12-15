"""時間の欄の字の読みの正本（芯/集計・芯/計算・初期設定/段の解決・書き込みの確かめの全部がここを読む。欄ごとに単位を決めない）。

決めた事（docs/設計/流し込みと検品.md §8・§9 段 7）: 時間の欄の書き方は `時:分` の 1 通りだけ。
  `7:30`＝7 時間 30 分。`161:20` のように時が 3 桁でもよい。分は 2 桁（00〜59）。半角の字だけ（全角・秒・空白は読まない）。
  例外は `時間.月の所定時間` だけ（`月の所定の時間`）。半角の正の小数（`161.36`）を時間の数のまま読む。分に丸めない。
書き方は検品の字の段（芯/設定の表.json の `書き方`・芯/検品.py）が先に照らす。ここは合格した書き方を数に直すだけで、
前に受けていた `7.5`（ほかの欄の時間の数）・`45分`・`7時間30分`・Sheets の数のセル（float）・時と分の取り違えの読みは畳んだ
（足りない形は LLM が原本を読み書き直す＝コードが見当で直さない）。
内の受け渡し（法の表/法の線.json の int・計算の中の Decimal）は時間の数として読む（負・有限でない数は読めない）。
返す物は分の Fraction（呼ぶ側が分に割り切れるかを照らす＝`整数の分`）。
"""
from __future__ import annotations

import re
from decimal import Decimal
from fractions import Fraction
from 芯.字 import そろえる   # NFKC の字のそろえ方の正本（時刻の字だけが使う・写しを持たない）
from 芯.字 import 空 as 空か   # 空の判定の正本（写しを持たない）


class 読めない時間の字(ValueError):
    """時間の欄の値が `時:分`（例 `7:30`）に読めない。"""


書き方 = "`7:30`（時:分）"

_時と分 = re.compile(r"(\d+):([0-5]\d)", re.ASCII)   # 検品の字の段の時間の形（芯/設定の表.json の 書き方）と同じ


def 分(v) -> Fraction | None:
    """時間の欄の値 → 分（Fraction）。空は None。`時:分` の字でなく、内の数（int・Decimal）でもなければ 読めない時間の字。"""
    if 空か(v):
        return None
    if isinstance(v, bool) or isinstance(v, float):
        raise 読めない時間の字(f"時間の値として読めない: {v!r}（{書き方}）")
    if isinstance(v, int):
        if v < 0:
            raise 読めない時間の字(f"負の時間: {v}")
        return Fraction(v) * 60
    if isinstance(v, Decimal):
        if not v.is_finite() or v < 0:
            raise 読めない時間の字(f"有限の 0 以上の数でない: {v}")
        return Fraction(v) * 60
    m = _時と分.fullmatch(v) if isinstance(v, str) else None
    if m:
        return Fraction(int(m.group(1)) * 60 + int(m.group(2)))
    raise 読めない時間の字(f"時間の字として読めない: {v!r}（{書き方}）")


時刻の形 = r"\d+:[0-5]\d(?::00)?"   # h:mm の形の正本（芯/設定 の 休憩の表 の字の中の h:mm もこれで探す＝写しを持たない）
_時刻 = re.compile(r"(-?)(" + 時刻の形 + ")")


def 時刻の分(v, 負も: bool = False) -> int:
    """時刻・時間の `h:mm`（`22:00`・`29:00`・`161:20`。全角も）→ 0:00 からの分の整数。h:mm でなければ 読めない時間の字（ValueError）。
    秒の付いた `08:30:00`（勤怠の書き出し・Sheets の時刻のセル）も読む。秒は `:00` だけ（0 でない秒は黙って落とさず読めない。時刻の秒は勤怠の書き出しの形のため残す＝時間の欄の `分` は秒を読まない）。
    負も=True は頭の `-` を負の分に読む（委託の差し引きの欄）。h:mm の読みの正本（芯/集計・芯/設定・入口/口・初期設定/入口の文脈・
    月次/勤怠の照らし の全部がここを呼ぶ＝写しを持たない）。範囲（24 時まで・48 時まで など）は呼ぶ側の照らし。"""
    s = そろえる(v, 大小も=False)
    m = _時刻.fullmatch(s)
    if not m or (m.group(1) and not 負も):
        raise 読めない時間の字(f"時刻の形でない（h:mm）: {v!r}")
    時, 分の字 = m.group(2).split(":")[:2]
    x = int(時) * 60 + int(分の字)
    return -x if m.group(1) else x


def 時刻の字を照らす(v, 負も: bool = False) -> tuple[int | None, str]:
    """h:mm の照らし（例外を投げない形）。通る時 (0:00 からの分, "")／空は (None, "")＝無い／外れは (None, 訳)。
    読みは `時刻の分` の 1 つ（h は何桁でもよい＝`7:20` も通す・秒は `:00` だけ）。初期設定 が 選べる値の外の返り に包む口。"""
    if 空か(v):
        return None, ""
    try:
        return 時刻の分(v, 負も), ""
    except 読めない時間の字 as e:
        return None, str(e)


def 時間(v) -> Fraction | None:
    """時間の欄の値 → 時間（Fraction）。`7:30`→15/2。空は None。読めなければ 読めない時間の字。"""
    x = 分(v)
    return None if x is None else x / 60


# `時間.月の所定時間` だけの追加の字。整数の字（`160`）は含めない（`160:00` か `160.0`）。ほかの時間の欄はこれを見ない。
月の所定の小数 = re.compile(r"(?:0|[1-9]\d*)\.\d+", re.ASCII)


def 月の所定の時間(v) -> Fraction | None:
    """`時間.月の所定時間` → 時間（Fraction）。空は None。読めなければ 読めない時間の字。
    `時:分`（`161:22`＝161 時間 22 分）は `時間` と同じ。半角の正の小数（`161.36`）は時間の数のまま
    （161.36 時間＝161 時間 21.6 分。21.6 分を 22 分にしない）。0 も Fraction で返す（範囲の照らしが止める）。
    整数の字・全角・文字混じり・float は読まない。ほかの時間の欄は `時間` のまま（小数の字を読まない）。"""
    if isinstance(v, str) and 月の所定の小数.fullmatch(v):
        x = Decimal(v)
        if not x.is_finite():
            raise 読めない時間の字(f"有限の数でない: {v!r}")
        return Fraction(x)
    return 時間(v)


def 月の所定の時間を読む(v):
    """書き込みの確かめ（芯/設定 の読み手）。読めれば時間の Fraction、空・読めない字は None。
    計算が `時間.月の所定時間` を読むのも `月の所定の時間`（芯/形.時間 がこの名だけそちらへ渡す）。"""
    if 空か(v):
        return None
    try:
        return 月の所定の時間(v)
    except 読めない時間の字:
        return None


def 整数の分(v) -> int | None:
    """時間の欄の値 → 分の整数。空は None。読めない・分に割り切れない（内の Decimal の `7.33`）は 読めない時間の字。"""
    x = 分(v)
    if x is None:
        return None
    if x.denominator != 1:
        raise 読めない時間の字(f"分に割り切れない時間: {v!r}")
    return int(x)
