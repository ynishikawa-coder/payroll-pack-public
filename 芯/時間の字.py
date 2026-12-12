"""時間の欄の字の読みの正本（芯/集計・芯/計算・初期設定/段の解決・書き込みの確かめの全部がここを読む。欄ごとに単位を決めない）。

決めた事（2026-12-01 オーナー）: 時間の字の読み方は全部の時間の欄で 1 つ。
  `7:30`      ＝時と分（7 時間 30 分）。`161:20` のように時が 3 桁でもよい。Sheets の経過時間 `8:00:00` も読む（秒は 00 だけ）
  `7.5`・`8`  ＝いつも時間（7.5 は 7 時間 30 分）。分と読む欄は無い（前は 委託.日当の境 だけが `7.5` を 7.5 分と読んだ）
  `45分`      ＝分は `分` を付けた時だけ
  `7時間30分`・`8時間` も読む
数（int・Decimal・Sheets の数のセルの float）は時間の数（float は repr の字で読む）。負・有限でない数・ほかの字（`1e2`・`+8`）は読めない。
返す物は分の Fraction（161.36 時間＝9681.6 分のような分に割り切れない時間も黙って丸めない＝分に割り切れる要る所は呼ぶ側が照らす）。
例外: セル（人が書く字）でない内の受け渡しは分の数のまま渡してよい＝この読みを通さない（芯/集計 から 芯/計算 への 委託.日ごとの実働
〔芯/計算/委託.py の 分にする〕・段の解決が分の数の字にして渡す 有給.1日の時間〔段の直し＝分の数〕）。
"""
from __future__ import annotations

import re
from decimal import Decimal, InvalidOperation
from fractions import Fraction
from 芯.字 import そろえる   # NFKC の字のそろえ方の正本（写しを持たない）


class 読めない時間の字(ValueError):
    """時間の欄の字が `7:30`・`7.5`・`45分`・`7時間30分` のどれにも読めない。"""


書き方 = "`7:30`（時と分）・`7.5`（時間の数＝7 時間 30 分）・`45分`（分は `分` を付けた時だけ）のどれか"

_時と分 = re.compile(r"(\d+):([0-5]\d)(?::00)?")
_語 = re.compile(r"(?:(\d+(?:\.\d+)?)時間)?(?:(\d+(?:\.\d+)?)分)?")
_数 = re.compile(r"\d+(?:\.\d+)?|\.\d+")


from 芯.字 import 空 as 空か   # 空の判定の正本（写しを持たない）


def 分(v) -> Fraction | None:
    """時間の欄の値 → 分（Fraction）。空は None。読めなければ 読めない時間の字。"""
    if 空か(v):
        return None
    if isinstance(v, bool):
        raise 読めない時間の字(f"時間の値として読めない: {v!r}")
    if isinstance(v, float):   # Sheets の数のセル。字にしてから読む（2 進の端数は repr の 10 進の字で落とす）
        if v != v or v in (float("inf"), float("-inf")):
            raise 読めない時間の字(f"有限の数でない: {v!r}")
        v = repr(v)
    if isinstance(v, int):
        if v < 0:
            raise 読めない時間の字(f"負の時間: {v}")
        return Fraction(v) * 60
    if isinstance(v, Decimal):
        if not v.is_finite() or v < 0:
            raise 読めない時間の字(f"有限の 0 以上の数でない: {v}")
        return Fraction(v) * 60
    s = そろえる(v, 大小も=False)
    m = _時と分.fullmatch(s)
    if m:
        return Fraction(int(m.group(1)) * 60 + int(m.group(2)))
    if _数.fullmatch(s):
        return Fraction(Decimal(s)) * 60
    m = _語.fullmatch(s)
    if m and (m.group(1) or m.group(2)):
        try:
            return Fraction(Decimal(m.group(1) or 0)) * 60 + Fraction(Decimal(m.group(2) or 0))
        except InvalidOperation:   # 正規表現で数の形だけを通すので起きない（念のため黙って通さない）
            pass
    raise 読めない時間の字(f"時間の字として読めない: {v!r}（{書き方}）")


時刻の形 = r"\d+:[0-5]\d(?::00)?"   # h:mm の形の正本（芯/設定 の 休憩の表 の字の中の h:mm もこれで探す＝写しを持たない）
_時刻 = re.compile(r"(-?)(" + 時刻の形 + ")")


def 時刻の分(v, 負も: bool = False) -> int:
    """時刻・時間の `h:mm`（`22:00`・`29:00`・`161:20`。全角も）→ 0:00 からの分の整数。h:mm でなければ 読めない時間の字（ValueError）。
    秒の付いた `08:30:00`（勤怠の書き出し・Sheets の時刻のセル）も読む。秒は `:00` だけ（上の `分` と同じ。0 でない秒は黙って落とさず読めない）。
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
    """時間の欄の値 → 時間（Fraction）。`7:30`→15/2・`45分`→3/4。空は None。読めなければ 読めない時間の字。"""
    x = 分(v)
    return None if x is None else x / 60


def 整数の分(v) -> int | None:
    """時間の欄の値 → 分の整数。空は None。読めない・分に割り切れない（`7.33`）は 読めない時間の字。"""
    x = 分(v)
    if x is None:
        return None
    if x.denominator != 1:
        raise 読めない時間の字(f"分に割り切れない時間: {v!r}")
    return int(x)


def 字にする(v) -> str:
    """セルの値の字（Sheets の数のセルの float は repr・Decimal は str・空白を落とし NFKC）。照らしの字をそろえる所はこれを通す。"""
    if isinstance(v, float):
        v = repr(v)
    return そろえる(v, 大小も=False)


def 時と分の取り違え(v) -> tuple[int, int] | None:
    """点つきの数の字（`160.30`・数のセルで届く `160.3`・float・Decimal）を時と分の取り違えと読んだ時の (時, 分)。
    点の後ろ 1 桁は 10 分刻み（`160.3`＝160:30 と書いたつもり）、2 桁はそのまま分。分が 0（`160.00`＝どちらでも同じ）・
    60 以上・3 桁以上・点の無い字は None（取り違えに読めない）。読みはいつも時間の数（この関数は問いを作る照らしだけ）。"""
    m = re.fullmatch(r"(\d+)\.(\d{1,2})", 字にする(v))
    if not m:
        return None
    分 = int(m.group(2)) * (10 if len(m.group(2)) == 1 else 1)
    return None if 分 == 0 or 分 >= 60 else (int(m.group(1)), 分)
