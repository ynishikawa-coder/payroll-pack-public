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


def test_書いた値が保存されなければ読戻しの赤を返す(monkeypatch):
    """読み返しは drive口 の 表へまとめて書く が束で 1 回する。ここは前の値（読んだ今の姿）を渡し、その赤を握り潰さない。"""
    d, p = 元.置き場を作る()
    渡した = []

    def 保存されない(sid, 書く, *, 前の値=None):
        渡した.append((書く, 前の値))
        raise drive口.版が違う("作り物: 読み返しが違う")

    monkeypatch.setattr(d, "表へまとめて書く", 保存されない)
    with pytest.raises(drive口.版が違う, match="読み返し"):
        元.出す.管理表へ当てる(d, p["管理表"], [_書く("給与計算", "", "完了")])
    assert 渡した == [([(drive口.範囲(元.月のタブ, _セル("給与計算")), [["完了"]])], [[[""]]])]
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
    with pytest.raises(drive口.版が違う, match="同じ鍵の行が別の中身"):
        元.出す.管理表へ当てる(d, p["管理表"], [{"する": "行を足す", "タブ": 元.月のタブ, "値": [row]}])
    assert d.物 == before


def _足す手順(支給年月):
    d, p = 元.置き場を作る()
    row = {"顧客ID": p["顧客ID"], "会社": p["会社"], "組": p["組"], "支給年月": 支給年月, "回": "月"}
    return d, p, [{"する": "行を足す", "タブ": 元.月のタブ, "値": [row]}]


def _その月の行(d, p, 支給年月):
    rows = 表.行の辞書(表.月の表, d.表を読む(p["管理表"], drive口.範囲(元.月のタブ)))
    return [r for r in rows if r["支給年月"] == 支給年月]


def test_2つの窓が同じ行を同時に足しても1行に揃える(monkeypatch):
    """窓 A・B が足す前に読んだ時はどちらも行が無い→両方が足す。読み戻しで上の行を勝ちにし、下の同じ行を空にする。"""
    d, p, plan = _足す手順("209903")
    append = d.表へ足す
    もう一方 = []

    def 同時に足す(sid, r, 値):
        if not もう一方:
            もう一方.append(1)
            append(sid, r, [list(x) for x in 値])   # 別の窓が同じ行を先に足した
        append(sid, r, 値)

    monkeypatch.setattr(d, "表へ足す", 同時に足す)
    元.出す.管理表へ当てる(d, p["管理表"], plan)
    assert len(_その月の行(d, p, "209903")) == 1
    monkeypatch.setattr(d, "表へ足す", append)
    元.出す.管理表へ当てる(d, p["管理表"], plan)   # もう一方の窓が後から読み戻しても 1 行のまま
    assert len(_その月の行(d, p, "209903")) == 1


def test_別の窓が同じ鍵を別の中身で先に足したら自分の行を空にして止める(monkeypatch):
    d, p, plan = _足す手順("209904")
    append = d.表へ足す
    先 = []

    def 先に別の中身(sid, r, 値):
        if not 先:
            先.append(1)
            h = d.表を読む(p["管理表"], drive口.範囲(元.月のタブ))[0]
            違う = dict(zip(h, 値[0]))
            違う["給与計算"] = "作り物の別の窓"
            append(sid, r, [[違う.get(k, "") for k in h]])
        append(sid, r, 値)

    monkeypatch.setattr(d, "表へ足す", 先に別の中身)
    with pytest.raises(drive口.版が違う, match="別の窓が先に"):
        元.出す.管理表へ当てる(d, p["管理表"], plan)
    rows = _その月の行(d, p, "209904")
    assert len(rows) == 1 and rows[0]["給与計算"] == "作り物の別の窓"


def test_前の値の無い値を書くは書かない():
    d, p = 元.置き場を作る()
    before = copy.deepcopy(d.物)
    with pytest.raises(drive口.版が違う, match="前の値を持たない"):
        元.出す.管理表へ当てる(d, p["管理表"], [{"する": "値を書く", "タブ": 元.月のタブ, "セル": _セル("給与計算"), "値": "完了"}])
    assert d.物 == before


def test_行の場所がずれても鍵で同じ行へ書く():
    """計画の後に別の窓が上へ行を差し込んだ（場所が 1 行ずれた）。鍵を持つ手順は書く時に行を引き直す。"""
    d, p = 元.置き場を作る()
    g = d.表を読む(p["管理表"], drive口.範囲(元.月のタブ))
    h, 行 = g[0], dict(zip(g[0], g[1]))
    鍵 = {k: 行.get(k, "") for k in 表.タブ(表.月の表)["鍵"]}
    よその行 = [{**行, "顧客ID": "作り物の別の会社"}.get(k, "") for k in h]
    d.表へ書く(p["管理表"], drive口.範囲(元.月のタブ, "A2"), [よその行, g[1]])   # 上に 1 行入った＝元の行は 3 行目へ
    元.出す.管理表へ当てる(d, p["管理表"], [{**_書く("給与計算", "", "一部完了"), "列": "給与計算", "鍵": 鍵}])
    rows = 表.行の辞書(表.月の表, d.表を読む(p["管理表"], drive口.範囲(元.月のタブ)))
    assert [r["給与計算"] for r in rows] == ["", "一部完了"]
