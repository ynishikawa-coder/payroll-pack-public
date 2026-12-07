"""出す・管理表・書く手順の Drive への呼びの数を数え、増えたら赤にする。値は全部作り物。

防ぐ故障: シートへの書きを 1 つずつ投げ、照らしと読み返しも 1 つずつ投げる＝本番で読み書きの上限（1 分あたりの数）に当たって止まる。
数は 作り物のDrive.呼びの数() の合計（外から呼んだ回数。束で読む・束で書くは 1 回、束の書きは塊の数も 1 つずつ数える）。上限の数は今の数で、減らした時はここも下げる。
"""
import sys
from pathlib import Path

import pytest

ここ = Path(__file__).resolve().parent
sys.path.insert(0, str(ここ))
import test_出す as 元  # noqa: E402
import test_出す_頭から終わりまで as 頭  # noqa: E402

置 = 頭.置


def _数(d):
    return sum(d.呼びの数().values())


def _書きの数(d):
    return sum(v for k, v in d.呼びの数().items() if k in ("表へ書く", "表へまとめて書く", "表へ足す", "格子を広げる"))


def _管理表の値を書く(n):
    d, p = 元.置き場を作る()
    列たち = ["給与計算", "止まりの訳"][:n]
    from test_管理表の保存 import _書く
    手順 = [_書く(列, "", f"作り物の値{i}") for i, 列 in enumerate(列たち)]
    d.呼びを数え直す()
    元.出す.管理表へ当てる(d, p["管理表"], 手順)
    return d


def test_出すを頭から終わりまで回す呼びの数(monkeypatch):
    """給与の回を頭から終わりまで出す。束ねる前は 合計 237・書き 13（表へ書く 10・表へ足す 3）。"""
    import drive口
    d, 根id, _ = 置._事務所(("2027.02支給（1月分）",), 年=2027, 会社の値=頭._会社の値())
    monkeypatch.setattr(drive口, "開く", lambda **_: d)
    d.呼びを数え直す()
    code, out = 頭._回す(monkeypatch, d, 根id, "給与")
    assert code == 0, out
    assert _書きの数(d) <= 7, d.呼びの数()
    assert sum(d.呼びの数().values()) <= 195, d.呼びの数()


def test_管理表の2つの値を書くは1回の読みと1回の束の書き():
    """束ねる前は 合計 6・書き 2（値ごとに 照らし・書き・読み返し）。"""
    d = _管理表の値を書く(2)
    assert d.呼びの数() == {"表をまとめて読む": 1, "表へまとめて書く": 1, "表へまとめて書く の塊": 1}, d.呼びの数()


def test_管理表の2つ目の値の前が違えば1つ目も書かない():
    import copy
    import drive口
    from test_管理表の保存 import _セル, _書く
    d, p = 元.置き場を作る()
    d.表へ書く(p["管理表"], drive口.範囲(元.月のタブ, _セル("止まりの訳")), [["作り物の別の窓"]])
    前 = copy.deepcopy(d.物)
    with pytest.raises(drive口.版が違う):
        元.出す.管理表へ当てる(d, p["管理表"], [_書く("給与計算", "", "完了"), _書く("止まりの訳", "", "作り物の訳")])
    assert d.物 == 前
