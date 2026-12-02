"""設定の数の形（額・数・率・時間・日数）に有限でない数（NaN・Infinity）が来ても芯へ入れない（作り物の値だけ）。

前は 設定.照らす が 選ぶ・端数の語・区分・組・休憩の表 の項目だけを照らし、数の形は素通しだった。
`Infinity` や `NaN` の字は Decimal として読めてしまうので、比べた所で落ちるか、掛けた所で無限の額になった。
今は 照らす が入口の 1 か所で数の形の値（年度つき・組の dict の中も）を照らし、有限でない数は外して（置いた値は無し）
外れ＝足りない値として返す（⟦鍵:給与計算/足りない時は計算せず問いで止める⟧。読む所がその人を止め＝行を出さず計算の問いにする）。
"""
from decimal import Decimal

import pytest
from 作る_計算 import 回す, 決まり

from 芯 import 設定

有限でない = "有限の数でない（NaN・Infinity は数として扱わない）"   # 期待の字は試験の側で書く（芯/設定.py の 有限でない訳 を読まない＝字が誤って変わると赤）
有限でない字 = ("NaN", "nan", "sNaN", "Infinity", "-Infinity", "inf", " Infinity ")
数の項目 = sorted((n, 所) for n, e in 設定.表().items() if e["形"] in 設定.数の形 for 所 in e["読む所"])


@pytest.mark.parametrize("名,所", 数の項目)
@pytest.mark.parametrize("字", 有限でない字)
def test_数の形の有限でない字は外れ(名, 所, 字):
    v, 外 = 設定.照らす({名: 字}, 所)
    assert [x.名 for x in 外] == [名]
    assert 名 not in v and 外[0].置いた is None   # 値を外す＝足りない値（何かで埋めない）
    assert f"」は{有限でない}（" in 外[0].文()


@pytest.mark.parametrize("値", [Decimal("NaN"), Decimal("Infinity"), float("nan"), float("inf")])
def test_有限でないDecimalとfloatも外れ(値):
    v, 外 = 設定.照らす({"雇保.本人負担率": 値}, "計算")
    assert [x.名 for x in 外] == ["雇保.本人負担率"] and "雇保.本人負担率" not in v


def test_dictの中の有限でない数も外れ():
    v, 外 = 設定.照らす({"住民税.6月分": {"2027": "Infinity"}, "社保.組合の率": {"健保の本人率%": "NaN"}}, "計算")
    assert sorted(x.名 for x in 外) == ["住民税.6月分", "社保.組合の率"]
    assert "住民税.6月分" not in v and "社保.組合の率" not in v


def test_勤務の型の中の有限でない数も外れ():
    v, 外 = 設定.照らす({"勤務の型": {"日勤": {"時間.日の所定": "NaN"}}}, "計算")
    assert [(x.名, x.型) for x in 外] == [("時間.日の所定", "日勤")]
    assert "時間.日の所定" not in v["勤務の型"]["日勤"]


@pytest.mark.parametrize("名,値", [("雇保.本人負担率", "0.006"), ("割増.時間外の率", "1.25"), ("時間.日の所定", "7:30"),
                                  ("支払.締め日", "末"), ("委託.みなし残業時間", "無し"), ("社保.標準報酬", "1,000,000"),
                                  ("住民税.6月分", {"2027": "1000"}), ("源泉.扶養の数", 2), ("割増.深夜の率", Decimal("0.25"))])
def test_有限の数と項目の語はそのまま(名, 値):
    v, 外 = 設定.照らす({名: 値}, "計算")
    assert 外 == [] and v[名] == 値


@pytest.mark.parametrize("名,字", [("割増.時間外の率", "Infinity"), ("雇保.本人負担率", "NaN"), ("割増.深夜の率", "Infinity"), ("時間.週の所定", "NaN")])
def test_計算は落ちずにその人を止めて問う(tmp_path, 名, 字):
    r = 回す(tmp_path, 決=決まり(**{名: 字}))
    assert r["人"][0]["状態"] == "止まった" and r["行"] == []   # 外した値を何かで埋めて払わない
    assert [d["項目"] for d in r["人"][0]["計算で足りない物"]] == [名]
    (q,) = [q for q in r["問い"] if q["何が無いか"].startswith(f"{名}「{字}」は{有限でない}（")]
    assert q["仕事"] == "計算" and q["拠り所"] == 名
