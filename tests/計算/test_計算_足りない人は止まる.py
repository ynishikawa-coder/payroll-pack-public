"""§11.8（締めと計算.md）: 足りない物が 1 つでもある人は見当で埋めず、項目の行を出さず 止まった になり、出口の関所を通らない。

作り物の会社 C1 の 1 人だけ。必ず埋める欄（人.区分）を空にして回す＝足りない物の 1 例。
- 人: 状態 止まった・計算で足りない物 [{項目, 日, 訳}]・項目の行は 0
- 問い: 仕事＝計算・見当を持たない
- 出口.関所.通す: その人を外し、理由は足りない物の訳
"""
import sys
from pathlib import Path

根 = Path(__file__).resolve().parents[2]
for p in (根, Path(__file__).resolve().parent):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))

from 作る_計算 import 回す, 人, 決まり  # noqa: E402
from 出口 import 関所  # noqa: E402


def test_足りない人は止まり行を出さず関所を通らない(tmp_path):
    決, 人の値 = 決まり(), 人()
    決.pop("人.区分", None)
    人の値.pop("人.区分", None)
    r = 回す(tmp_path, 決=決, 人の値=人の値)
    p = r["人"][0]
    assert p["状態"] == "止まった", p
    assert p["計算で足りない物"] and all(set(a) == {"項目", "日", "訳"} for a in p["計算で足りない物"]), p
    assert any("人.区分" in a["訳"] for a in p["計算で足りない物"]), p
    assert r["行"] == [] and r["人の状態"] == {("2027-02", "C1", "0001"): "止まった"}
    q = [q for q in r["問い"] if "人.区分" in q["何が無いか"]]
    assert len(q) == 1 and q[0]["仕事"] == "計算" and "見当" not in q[0], q
    通 = 関所.通す(r["行"], r["人の状態"], {(x["支給月"], x["会社"], x["NO"]): [a["訳"] for a in x["計算で足りない物"]] for x in r["人"]})
    assert 通.行たち == () and [x.NO for x in 通.外した人たち] == ["0001"]
    assert any("人.区分" in t for t in 通.外した人たち[0].理由), 通.外した人たち[0].理由
