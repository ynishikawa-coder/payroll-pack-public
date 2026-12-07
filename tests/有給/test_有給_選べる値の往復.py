"""有給/有給.py が読む選べる値（芯/設定の表.json を種で読む 芯の設定.選べる値）と、初期設定/項目.json の新しい字（値の形＝選べる値・
選択肢）が往復で同じ並びか（段2 窓10d・書く側の往復の試験）。

防ぐ故障: 窓1（#822）で項目の字が新しい形へ移った後も、有給.py が項目.json の古い `選べる値`（「・」でつないだ字）と
写した並び（付与の表の値）を読んでいた。古い字が消えると KeyError で止まり、片方だけ直すと選べる値が食い違って
正しい値を「選べる値の外」と止める（逆に外の値を通す）。値は作り物だけ。
"""
import importlib.util
from pathlib import Path

import pytest

import 有給.有給 as Y
from 芯 import 設定 as 芯の設定

根 = Path(__file__).resolve().parents[2]
_spec = importlib.util.spec_from_file_location("試験_型の口", 根 / "初期設定" / "型の口.py")
型の口 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(型の口)

# 有給.py が読む名（名の正本は有給.py 自身）
読む名 = (Y.一日の賃金の名, Y.付与の表の名)


@pytest.mark.parametrize("名", 読む名)
def test_芯の選べる値と項目の選択肢が往復で同じ(名):
    芯 = 芯の設定.選べる値(名)
    assert 芯, f"{名} の選べる値が 芯/設定の表.json に無い"
    assert 型の口.項目の値の形(名) == "選べる値"
    assert tuple(型の口.項目の選択肢(名)) == tuple(芯)


def test_有給py_は項目jsonの古い選べる値の字と写しを読まない():
    src = (根 / "有給" / "有給.py").read_text(encoding="utf-8")
    assert '["選べる値"]' not in src and "付与の表の値" not in src


def test_付与日数_が分ける語は選べる値の中():
    """付与日数 は 会社の表（法以上） で会社の表へ分ける。その語が選べる値から消えると黙って法の表で数える。"""
    assert "会社の表（法以上）" in 芯の設定.選べる値(Y.付与の表の名)


@pytest.mark.parametrize("名", 読む名)
def test_選べる値のどれも通り外は止める(名):
    from decimal import Decimal
    for v in 芯の設定.選べる値(名):
        if 名 == Y.一日の賃金の名:
            assert Y.一日の賃金({名: v}) == (v, None)
        else:
            数, 訳, _ = Y.付与日数(0, Decimal(10), "通常", {名: v, "有給.会社の表": "11,12,13,14,16,18,20"})
            assert 訳 is None and 数 is not None
    if 名 == Y.一日の賃金の名:
        値, 訳 = Y.一日の賃金({名: "作り物の外の字"})
        assert 値 is None and "選べる値" in 訳
    else:
        数, 訳, _ = Y.付与日数(0, Decimal(10), "通常", {名: "作り物の外の字"})
        assert 数 is None and 訳[0] == 名
