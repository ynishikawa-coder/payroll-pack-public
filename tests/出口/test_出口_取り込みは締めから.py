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
    assert "_委託を載せるかの止め(" in 源 and '"会社の問い"' in 源 and '"仕事": "締め"' in 源


def test_締めた人は取り込みか訳つきで返る():
    """(2) 締めた人は 取り込み に載るか、載らない訳つきで返る（黙って抜けない）。値は形だけ（人・金額を持たない）。"""
    値, 載らない, 赤 = 月次._締めた勤怠の値({"書く行": [{"NO": "1"}], "月の数": {}})
    assert 値 == {} and [x["NO"] for x in 載らない] == ["1"] and all(x["訳"] for x in 載らない)
    assert "載らない人" in inspect.signature(出す._締めた勤怠の取り込みを出す).parameters
    assert '"取り込みに載らない人"' in inspect.getsource(出す.締める)


def test_月の数の無い締めた人は訳が決まる時だけ載らない人で他は赤():
    """役員の線は 文脈.勤怠を取らない人（芯/形.勤怠が要るか の 1 か所）を読む。訳の決まらない欠けは赤＝成功に数えない。"""
    z = {"書く行": [{"NO": "1"}, {"NO": "2"}, {"NO": "3"}], "月の数": {}, "勤怠を給与に使わない人": ["1"]}
    _, 載らない, 赤 = 月次._締めた勤怠の値(z, ["2"])
    assert [x["NO"] for x in 載らない] == ["1", "2", "3"]
    assert len(赤) == 1 and 赤[0].startswith("3:")
    assert '.get("勤怠を取らない人"' in inspect.getsource(月次)


def test_0人と取り込みの赤は成功にしない():
    """0 人・0 行・失敗は非 0 で止めて知らせる（黙って空の出す物・空の締めで 0 を返さない）。"""
    出す源 = inspect.getsource(出す._出す)
    assert "出す人が 0 人" in 出す源 and "出せる人が 0 人" in 出す源
    締め源 = inspect.getsource(出す._締める)
    assert "締める人が 0 人" in 締め源 and 'out.get("取り込みの赤")' in 締め源
    assert "code = 2" in inspect.getsource(出す.締める)
    assert "_取り込みが要らない月か(取り込み, out)" in inspect.getsource(出す.締める)


def test_取り込みを飛ばす0は取り込みが要らない印の人だけの時():
    """取り込みを飛ばす 0 は、月次が「取り込みが要らない」と印した人（固定月給・役員報酬だけ）だけの時に限る。
    委託の答え待ち・止めた人・取り込みの赤・形の誤り（人を持たない出す物）は 0 にしない。_締める は印を落とさない。"""
    from types import SimpleNamespace as 物
    空 = 物(物="取り込み", 人=[])
    要らない = {"NO": "1", "訳": "固定月給", "取り込みが要らない": True}
    assert 出す._取り込みが要らない月か(空, {"取り込みに載らない人": [要らない]})
    assert not 出す._取り込みが要らない月か(空, {"取り込みに載らない人": [要らない, {"NO": "2", "訳": "委託の答え待ち"}]})
    assert not 出す._取り込みが要らない月か(空, {"取り込みに載らない人": [要らない], "止めた人": [{"NO": "3"}]})
    assert not 出す._取り込みが要らない月か(空, {"取り込みに載らない人": [要らない], "取り込みの赤": ["x"]})
    assert not 出す._取り込みが要らない月か(空, {"取り込みに載らない人": []})
    assert not 出す._取り込みが要らない月か(物(物="取り込み", 人=["4"]), {"取り込みに載らない人": [要らない]})
    assert not 出す._取り込みが要らない月か(物(物="取り込み"), {"取り込みに載らない人": [要らない]})   # 形の誤り＝0 人と読まない
    assert '"取り込みが要らない": True' in inspect.getsource(出す._締める)
