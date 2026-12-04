"""項目の仕事（締め／計算）の正本は 初期設定/項目.json の 仕事 の 1 つだけで、決める 3 か所（型の口.項目の仕事・
設問._仕事・質問と回答._項目の仕事）が同じ答えを返す試験。項目の問いは芯が種に付けた 仕事 より正本が勝つ。
直す前の形（3 か所がそれぞれ 項目.json を読む）では落ちる。"""
import inspect
import sys
from pathlib import Path

import pytest

根 = Path(__file__).resolve().parents[2]
if str(根) not in sys.path:
    sys.path.insert(0, str(根))
from 初期設定 import 型の口 as 口  # noqa: E402
from 初期設定 import 設問  # noqa: E402
from 初期設定 import 質問と回答 as qa  # noqa: E402

名たち = [it["項目"] for it in 口.項目たち()]


def test_仕事の選べる値は型の1_問いの仕事の列と質問と回答で同じ():
    assert 口.仕事たち() == tuple(qa.仕事たち()) == ("締め", "計算")


@pytest.mark.parametrize("名", 名たち)
def test_3か所が項目ごとに同じ仕事を返す(名):
    v = 口.項目の仕事(名)
    assert v in 口.仕事たち()
    assert 設問._仕事({}, 名) == qa._項目の仕事(名) == v


def test_知らない名は項目の仕事がNoneで設問は止める():
    assert 口.項目の仕事("作り物.知らない項目") is None and qa._項目の仕事("作り物.知らない項目") is None
    with pytest.raises(KeyError):
        設問._仕事({}, "作り物.知らない項目")


def test_仕事が選べる値の外なら空で決まらない(monkeypatch):
    元 = 口.項目たち()
    for m in (口, 設問.口):   # 設問 は 型の口 を自分の名で読み込む＝両方に同じ作り物の項目を渡す
        monkeypatch.setattr(m, "項目たち", lambda: [{**元[0], "仕事": "作り物"}, {**元[1], "仕事": ""}])
    assert 口.項目の仕事(元[0]["項目"]) == "" == 口.項目の仕事(元[1]["項目"])
    assert 設問._仕事({}, 元[0]["項目"]) == qa._項目の仕事(元[0]["項目"]) == ""


@pytest.mark.parametrize("関数", [設問._仕事, qa._項目の仕事])
def test_決める所は項目の仕事を直に読まず正本を呼ぶ(関数):
    字 = inspect.getsource(関数)
    assert "項目の仕事(" in 字
    assert 'it.get("仕事")' not in 字 and "項目たち()" not in 字 and "口.項目(" not in 字


@pytest.mark.parametrize("仕事", ["締め", "計算"])
def test_項目の問いは種の付けた仕事より項目の仕事の正本が勝つ(仕事):
    """芯（芯/計算 は いつも 計算・芯/集計 は 締め）は初期設定を import できず、止めた所の 仕事 を種に付ける。
    項目の問いは種の 仕事 を見ず、正本の 仕事 になる。"""
    名 = next(n for n in 名たち if 口.項目の仕事(n) == 仕事)
    逆 = "計算" if 仕事 == "締め" else "締め"
    assert 設問._仕事({"仕事": 逆, "出所": "計算"}, 名) == 仕事
