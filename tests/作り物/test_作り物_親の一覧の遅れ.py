"""見張り: 出す.py が置いた後に親のフォルダを読み直す照らしは、Drive の一覧の遅れ（置いた直後は 0 件）を「置けなかった」と読まない。

根: _親に1つだけ が 1 回だけ読み直していた＝Drive の一覧は置いた直後に新しい物を出さない事があり、置けた物を
「置いた物が無い」と止め、書く途中で止まった（残った物・戻し方）を返していた。
注入: 作り物の口が初めの読みで 0 件・次で 1 件を返す → 待って読み直し通る。ずっと 0 件・別の id・2 件 は今までどおり止める。
"""
import importlib.util
import sys
from pathlib import Path

import pytest

根 = Path(__file__).resolve().parents[2]


def _出す():
    if "出口_出す_親の一覧の遅れ" not in sys.modules:
        spec = importlib.util.spec_from_file_location("出口_出す_親の一覧の遅れ", 根 / "出口" / "出す.py")
        m = importlib.util.module_from_spec(spec)
        sys.modules["出口_出す_親の一覧の遅れ"] = m
        spec.loader.exec_module(m)
    return sys.modules["出口_出す_親の一覧の遅れ"]


class _遅れる口:
    def __init__(self, 返し):
        self.返し = list(返し)
        self.読んだ = 0

    def 名で引く(self, _親, _名):
        self.読んだ += 1
        x = self.返し.pop(0) if len(self.返し) > 1 else self.返し[0]
        if isinstance(x, Exception):
            raise x
        return x


@pytest.fixture
def 出す(monkeypatch):
    m = _出す()
    待った = []
    monkeypatch.setattr(m, "_待つ", 待った.append)
    m._待った = 待った
    return m


def test_初めの読みが0件でも待って読み直せば通る(出す):
    口 = _遅れる口([None, None, {"id": "f1"}])
    出す._親に1つだけ(口, "親", "作り物の名", "f1")
    assert 口.読んだ == 3 and len(出す._待った) == 2


def test_ずっと0件なら限りの回数で止める(出す):
    口 = _遅れる口([None])
    with pytest.raises(RuntimeError, match="置いた物が無い"):
        出す._親に1つだけ(口, "親", "作り物の名", "f1")
    assert 口.読んだ == len(出す._読み直しの間) + 1 and 出す._待った == list(出す._読み直しの間)


def test_別のidと2件は待たずに止める(出す):
    with pytest.raises(RuntimeError, match="置いた物が無い"):
        出す._親に1つだけ(_遅れる口([{"id": "別"}]), "親", "作り物の名", "f1")
    with pytest.raises(RuntimeError, match="1 つでない"):
        出す._親に1つだけ(_遅れる口([LookupError("2 件")]), "親", "作り物の名", "f1")
    assert 出す._待った == []
