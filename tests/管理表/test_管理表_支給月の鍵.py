"""管理表「月の表」の鍵の支給年月は 6 桁の YYYYMM だけ: ほかの形（`YYYY-MM`・`YYYY.MM支給`・置き場の字）は渡しても行に在っても拒む。作り物だけ。

防ぐ故障: 字の形の違う同じ月を別の月と見て 2 行目を起こす／読めない行を黙って飛ばして「行が無い」と見る／同じ鍵の 2 行のどちらかに書く。
"""
import importlib.util
from pathlib import Path

import pytest

根 = Path(__file__).resolve().parents[2]
_spec = importlib.util.spec_from_file_location("管理表_試験_支給月の鍵", 根 / "管理表" / "管理表.py")
管理表 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(管理表)

組 = "作り物の組"
一覧 = [管理表.型の口.見出し("管理表", "会社"), ["901", "作り物の会社", 組, "", "毎月"]]
h = 管理表.見出し(管理表.月の表)


def 行(支給年月, 回="月", **kw):
    d = {k: "" for k in h}
    d.update({"顧客ID": "901", "会社": "作り物の会社", "組": 組, "支給年月": 支給年月, "回": 回, **kw})
    return [d[k] for k in h]


def 済(値, 支給年月="209902", 段="②質問"):
    return 管理表.済んだ日({"今の値": 値, "会社の一覧": 一覧, "受け持つ組": 組, "顧客ID": "901", "支給年月": 支給年月,
                         "回": "月", "段": 段, "今日": "20990210"})


@pytest.mark.parametrize("v", ["209902", "209912", "200001"])
def test_6桁の年月は受ける(v):
    assert 管理表.年月(v) == v


@pytest.mark.parametrize("v", ["2099-02", "2099.02支給", "2099.02支給（1月分）", "2099/02", "20992", "209900", "209913", "", None, "２０９９０２"])
def test_6桁でない年月は拒む(v):
    with pytest.raises(管理表.拒む):
        管理表.年月(v)


@pytest.mark.parametrize("v", ["2099-02", "2099.02支給"])
def test_月の行は6桁でない支給年月を拒む(v):
    with pytest.raises(管理表.拒む):
        管理表.月の行({"会社の一覧": 一覧, "今の値": [h], "支給年月": v})


def test_6桁で渡せば在る行に書く():
    手 = 済([h, 行("209902", **{"①原本の回収": "20990201"})])
    assert [(x["する"], x["列"], x["値"]) for x in 手 if x["列"] == "②質問"] == [("値を書く", "②質問", "20990210")]


@pytest.mark.parametrize("v", ["2099-02", "2099.02支給"])
def test_済んだ日の鍵も6桁でなければ拒む(v):
    with pytest.raises(管理表.拒む):
        済([h, 行("209902")], 支給年月=v)


@pytest.mark.parametrize("v", ["2099-02", "2099.02支給（1月分）", "壊れた字"])
def test_行の支給年月が読めなければ黙って飛ばさず拒む(v):
    with pytest.raises(管理表.拒む, match="6 桁"):
        済([h, 行(v)])


def test_同じ鍵の行が2つなら拒む():
    with pytest.raises(管理表.拒む, match="2 つ"):
        済([h, 行("209902"), 行("209902")])


def test_回の違う同じ月は別の行():
    手 = 済([h, 行("209902", "賞与"), 行("209902", "月", **{"①原本の回収": "20990201"})])
    assert [x["セル"] for x in 手 if x["列"] == "②質問"] == [f"{管理表.列の字(h.index('②質問'))}3"]
