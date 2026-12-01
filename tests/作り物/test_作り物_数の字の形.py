"""見張り: 出口が読む数の字は、桁と小数点だけの書き方を数にする（作り物の値だけ）。

根: 出口/行.py の 数にする が字を Decimal へそのまま渡していた＝Decimal の書き方（指数 1e3・inf・nan・桁の区切りの _）も
数として通り、給与ソフトの出力や台帳の字の誤りが「1000 円」「無限」「数でない数」として照らしや取り込みへ進んだ。
注入: 指数・無限・NaN・区切りの字と、有限でない Decimal → どの口（数にする・字を数に・字を分に）でも止まる。
"""
import sys
from decimal import Decimal
from pathlib import Path

import pytest

根 = Path(__file__).resolve().parents[2]
if str(根) not in sys.path:
    sys.path.insert(0, str(根))
from 出口 import 形  # noqa: E402
from 出口.行 import 数にする  # noqa: E402

崩れた字 = ["1e3", "1E3", "inf", "-Infinity", "nan", "NaN", "sNaN", "1_000", "0x10", "1.2.3", "+", "."]


@pytest.mark.parametrize("字", 崩れた字)
def test_数でない書き方は止める(字):
    with pytest.raises(ValueError, match="数でない"):
        数にする(字)
    with pytest.raises(ValueError):
        形.字を数に(字, "円", None)
    with pytest.raises(ValueError):
        形.字を分に(字, "10進")


@pytest.mark.parametrize("値", [Decimal("Infinity"), Decimal("-Infinity"), Decimal("NaN")])
def test_有限でないDecimalは止める(値):
    with pytest.raises(ValueError, match="数でない"):
        数にする(値)


@pytest.mark.parametrize("字,数", [("1234", "1234"), ("-5", "-5"), ("+7", "7"), ("12.50", "12.50"), (".5", "0.5"),
                                  ("3.", "3"), (" 42 ", "42")])
def test_桁と小数点の字は今までどおり数にする(字, 数):
    assert 数にする(字) == Decimal(数)


def test_円の字の飾りは今までどおり外す():
    assert 形.字を数に("¥1,234円", "円", None) == Decimal("1234")
    assert 形.字を数に("", "円", None) is None
    assert 形.字を分に("1.5", "10進") == Decimal("90.0")


def test_全角の桁は今までどおり数にする():
    assert 数にする("１２３") == Decimal("123")


# 全角でない互換の字（NFKC なら桁に化ける字）とほかの文字の桁（١٢・१）は数でない。期待値: どれも止まる
互換の字 = ["①", "⑩", "⑳", "㉑", "㊿", "⓪", "⓵", "❶", "➀", "²", "¹²³", "₃", "⒈", "⑴", "Ⅳ", "ⅻ", "١٢", "१"]


@pytest.mark.parametrize("字", 互換の字)
def test_丸数字や上付きは数にしない(字):
    with pytest.raises(ValueError, match="数でない"):
        数にする(字)
    with pytest.raises(ValueError):
        形.字を数に(字 + "円", "円", None)
    with pytest.raises(ValueError):
        形.字を分に(字, "10進")


@pytest.mark.parametrize("字,数", [("１２３", "123"), ("－５", "-5"), ("＋７", "7"), ("１２．５", "12.5"),
                                  ("．５", "0.5"), ("１2３", "123"), ("　４２　", "42")])
def test_全角の桁と符号と小数点は数にする(字, 数):
    assert 数にする(字) == Decimal(数)


def test_全角の桁は字を数にと字を分にでも読む():
    assert 形.字を数に("¥１,２３４円", "円", None) == Decimal("1234")
    assert 形.字を分に("１．５", "10進") == Decimal("90.0")
