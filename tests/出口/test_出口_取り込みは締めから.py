"""取り込みは締めた勤怠から締めの時に出て、計算を待たない（作り物の人・Drive の値を使わず、形と道だけを照らす）。"""
import inspect

import pytest

import 月次
from 出口 import 書き口
from 出口 import 出す


def test_取り込みの入力は締めた勤怠():
    引数 = list(inspect.signature(書き口.締めた勤怠の取り込み).parameters)
    assert 引数[0] == "締めた勤怠"


def test_取り込みは関所を通った計算の行を受けない():
    with pytest.raises(TypeError):
        書き口._締めた勤怠を読む([], "2026-12")


def test_締めの道が取り込みを組む():
    源 = inspect.getsource(月次._回す)
    assert "_締めの取り込み(" in 源 and "_取り込みへ(_締めた勤怠の値(" not in 源
    源 = inspect.getsource(月次._締めの取り込み)
    assert "_取り込みへ(" in 源 and "勤怠だけ=True" in 源
    assert 'pop("出口"' not in inspect.getsource(月次.月を締める)


def test_計算の道は取り込みを組まない():
    assert 月次.計算で出す物 == ("支給控除一覧",)
    assert "取り込み" not in 月次.計算で出す物
    assert "揃い=計算で出す物" in inspect.getsource(月次._回す)
    源 = inspect.getsource(月次._出口へ)
    assert '"取り込み" in 揃い' in 源


def test_締める口が取り込みを置く():
    源 = inspect.getsource(出す.締める)
    assert "_締めた勤怠の取り込みを出す(" in 源
    assert "出口=出口" in inspect.getsource(出す.読んで回す)


def test_取り込みの赤は締めを止めない():
    """(1) 取り込みは締めの返りを作った後に組み、組めない時は 取り込みの赤 で返す（締めの赤にしない）。"""
    源 = inspect.getsource(月次._締めの取り込み)
    assert "except (ValueError, TypeError, KeyError)" in 源 and '"取り込みの赤"' in 源
    assert '"赤"' not in 源.replace('"取り込みの赤"', "")
    源 = inspect.getsource(出す._締める)
    assert '"取り込みの赤"' in 源


def test_委託の答え待ちは締めの問いで聞く():
    源 = inspect.getsource(月次._締めの取り込み)
    assert "_委託を載せるかの仮(" in 源 and '"会社の問い"' in 源 and '"仕事": "締め"' in 源


def test_締めた人は取り込みか訳つきで返る():
    """(2) 締めた人は 取り込み に載るか、載らない訳つきで返る（黙って抜けない）。値は形だけ（人・金額を持たない）。"""
    値, 載らない = 月次._締めた勤怠の値({"書く行": [{"NO": "1"}], "月の数": {}})
    assert 値 == {} and [x["NO"] for x in 載らない] == ["1"] and all(x["訳"] for x in 載らない)
    assert "載らない人" in inspect.signature(出す._締めた勤怠の取り込みを出す).parameters
    assert '"取り込みに載らない人"' in inspect.getsource(出す.締める)
