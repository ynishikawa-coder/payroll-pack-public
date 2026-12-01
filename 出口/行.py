"""人×項目の縦の行（芯の出す物・読み口の出す物の両方がこの形）。

形の正本は docs/設計/確かめと仮.md §2・§3。この部品は Drive を開かない（Drive を開くのは 出口/出す.py だけ）。渡された値を受けて返すだけ。
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from decimal import Decimal, InvalidOperation

確定 = "確定"
仮 = "仮"

_支給月の形 = re.compile(r"^(\d{4})-(0[1-9]|1[0-2])(-賞与)?$")


def 支給月を確かめる(支給月: str) -> str:
    """`YYYY-MM` か `YYYY-MM-賞与` だけを通す。"""
    if not isinstance(支給月, str) or not _支給月の形.match(支給月):
        raise ValueError(f"支給月の形が違う: {支給月!r}（YYYY-MM か YYYY-MM-賞与）")
    return 支給月


def 賞与か(支給月: str) -> bool:
    return 支給月を確かめる(支給月).endswith("-賞与")


def 支給月の並び(支給月: str) -> tuple[int, int, int]:
    """並べる鍵。同じ月の賞与は給与の後ろ。"""
    m = _支給月の形.match(支給月を確かめる(支給月))
    return int(m.group(1)), int(m.group(2)), 1 if m.group(3) else 0


_数の字 = re.compile(r"[+-]?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)")
# 数として受ける字の表（これ 1 つが正本）: 全角の桁・符号・小数点だけを半角へ写す。NFKC のような広い直しは当てない
# ＝丸数字（①）・上付き（²）・点つき（⒈）・ローマ数字（Ⅳ）・ほかの文字の桁は写らず、下の形で止まる。
_数の字の写し = str.maketrans("０１２３４５６７８９＋－．", "0123456789+-.")


def 数にする(値) -> Decimal:
    """値を Decimal にする（float は受けない＝丸めの誤りを持ち込まない）。"""
    if isinstance(値, bool) or isinstance(値, float):
        raise TypeError(f"値は Decimal・int・字で渡す（{type(値).__name__} は受けない）: {値!r}")
    if isinstance(値, Decimal):
        if not 値.is_finite():
            raise ValueError(f"数でない値（有限でない）: {値!r}")
        return 値
    if isinstance(値, int):
        return Decimal(値)
    if isinstance(値, str):
        # 桁と小数点だけを数と読む（Decimal の書き方の 指数 1e3・inf・nan・区切りの _ は数でない）
        字 = 値.strip().translate(_数の字の写し)   # 全角の桁・符号・小数点は半角と同じに読む（表の外の字は写さない）
        if not _数の字.fullmatch(字):
            raise ValueError(f"数でない値: {値!r}")
        try:
            return Decimal(字)
        except InvalidOperation:
            raise ValueError(f"数でない値: {値!r}") from None
    raise TypeError(f"値の形が違う: {値!r}")


@dataclass(frozen=True)
class 行:
    支給月: str
    会社: str
    NO: str
    項目: str
    値: Decimal
    出所: str = ""
    状態: str = ""          # 書かなければ仮に数える（関所は `確定` だけを通す）
    見当: str = ""
    見当の拠り所: tuple[str, ...] = field(default_factory=tuple)   # 拠り所 1 つが 1 つ（字に繋がない・1 つが関所の理由 1 つ）
    問いの番号: tuple[str, ...] = field(default_factory=tuple)

    @property
    def 人(self) -> tuple[str, str, str]:
        return (self.支給月, self.会社, self.NO)

    @property
    def 鍵(self) -> tuple[str, str, str, str]:
        return (self.支給月, self.会社, self.NO, self.項目)


def 拠り所の並び(x) -> tuple[str, ...]:
    """見当の拠り所を並び（拠り所 1 つが 1 つ）にする。並びはそのまま、字は 1 つの拠り所（区切りの字で割らない＝拠り所の字は「・」「、」を含みうる）。"""
    if x is None or x == "":
        return ()
    if isinstance(x, str):
        return (x,)
    if not isinstance(x, (list, tuple)):
        raise TypeError(f"見当の拠り所 は字の並び（list・tuple）か字で渡す（{type(x).__name__} は受けない）: {x!r}")
    return tuple(dict.fromkeys(str(v) for v in x if v is not None and str(v) != ""))


def 行にする(d) -> 行:
    """窓が渡す dict（列の名は設計書のまま）を 行 にする。"""
    if isinstance(d, 行):
        return d
    要る = ("支給月", "会社", "NO", "項目", "値")
    無い = [k for k in 要る if k not in d]
    if 無い:
        raise ValueError(f"人×項目の行に列が無い: {'・'.join(無い)}")
    問い = d.get("問いの番号") or ()
    if isinstance(問い, str):
        問い = tuple(x for x in re.split(r"[・,、\s]+", 問い) if x)
    値 = d["値"]
    return 行(
        支給月=支給月を確かめる(str(d["支給月"])),
        会社=str(d["会社"]),
        NO=str(d["NO"]),
        項目=str(d["項目"]),
        値=数にする(値) if 値 is not None and 値 != "" else None,
        出所=str(d.get("出所") or ""),
        状態=str(d.get("状態") or ""),
        見当=str(d.get("見当") or ""),
        見当の拠り所=拠り所の並び(d.get("見当の拠り所")),
        問いの番号=tuple(問い),
    )


def 行たちにする(rows) -> list[行]:
    out = [行にする(r) for r in rows]
    見た = set()
    for r in out:
        if r.鍵 in 見た:
            raise ValueError(f"同じ人×項目が 2 行ある: {'・'.join(r.鍵)}")
        見た.add(r.鍵)
    return out
