"""管理表の差分書込みで、競合・応答欠落・読戻しの不一致を見逃さない。値は作り物。"""
import copy

import pytest

import drive口
import test_出す as 元
from 管理表 import 管理表 as 表


def _セル(列):
    return 表.列の字(表.見出し(表.月の表).index(列)) + "2"


def _書く(列, 前, 値):
    return {"する": "値を書く", "タブ": 元.月のタブ, "セル": _セル(列), "前": 前, "値": 値}


def test_変更するセルだけを照合し別列の人の追記を残す():
    d, p = 元.置き場を作る()
    d.表へ書く(p["管理表"], drive口.範囲(元.月のタブ, _セル("止まりの訳")), [["作り物の担当者の追記"]])
    元.出す.管理表へ当てる(d, p["管理表"], [_書く("給与計算", "", "一部完了")])
    row = 元.月の表を読む(d, p)
    assert row["給与計算"] == "一部完了" and row["止まりの訳"] == "作り物の担当者の追記"


def test_計画の後に変更セルが変わったら上書きしない():
    d, p = 元.置き場を作る()
    d.表へ書く(p["管理表"], drive口.範囲(元.月のタブ, _セル("給与計算")), [["要再処理"]])
    before = copy.deepcopy(d.物)
    with pytest.raises(drive口.版が違う, match="前の値と違う"):
        元.出す.管理表へ当てる(d, p["管理表"], [_書く("給与計算", "", "完了")])
    assert d.物 == before


def test_書いた値が保存されなければ読戻しで拒む(monkeypatch):
    d, p = 元.置き場を作る()
    monkeypatch.setattr(d, "表へ書く", lambda *a, **k: None)
    with pytest.raises(drive口.版が違う, match="読戻し"):
        元.出す.管理表へ当てる(d, p["管理表"], [_書く("給与計算", "", "完了")])
    assert 元.月の表を読む(d, p)["給与計算"] == ""


def test_追加後の応答欠落は同じ手順の再開で二重行にしない(monkeypatch):
    d, p = 元.置き場を作る()
    row = {"顧客ID": p["顧客ID"], "会社": p["会社"], "組": p["組"], "支給年月": "209902", "回": "月"}
    plan = [{"する": "行を足す", "タブ": 元.月のタブ, "値": [row]}]
    append = d.表へ足す

    def 応答だけ落ちる(*args, **kwargs):
        append(*args, **kwargs)
        raise OSError("作り物の応答欠落")

    monkeypatch.setattr(d, "表へ足す", 応答だけ落ちる)
    with pytest.raises(OSError, match="応答欠落"):
        元.出す.管理表へ当てる(d, p["管理表"], plan)
    monkeypatch.setattr(d, "表へ足す", append)
    元.出す.管理表へ当てる(d, p["管理表"], plan)
    rows = 表.行の辞書(表.月の表, d.表を読む(p["管理表"], drive口.範囲(元.月のタブ)))
    assert len([r for r in rows if r["支給年月"] == "209902"]) == 1


def test_同じ鍵に違う内容を追加しようとしたら再読を求める():
    d, p = 元.置き場を作る()
    row = {**元.月の表を読む(d, p), "給与計算": "完了"}
    before = copy.deepcopy(d.物)
    with pytest.raises(drive口.版が違う, match="同じ鍵の行が変わっている"):
        元.出す.管理表へ当てる(d, p["管理表"], [{"する": "行を足す", "タブ": 元.月のタブ, "値": [row]}])
    assert d.物 == before
