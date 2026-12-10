"""止める人を仕事（締め／計算）で分ける口の形（受入: 計算の問いだけの人は締めで止まらず、計算で止まる）。

防ぐ故障: 問いの仕事を見ずに全部を 締め として渡すと、計算の問いだけの人（支給日・料率など締めに要らない値の問い）まで
締めで止まり、締まった勤怠が書けない。逆に仕事の決まらない問い（候補が無い・割れる）を外すと、足りない人を止めずに通す。
ここは関数の入出力の形だけを照らす（社員・Drive の値は持たない。項目の名は 項目.json の正本から引く）。
"""
import importlib.util
import json
import sys
from pathlib import Path
from types import SimpleNamespace

根 = Path(__file__).resolve().parent.parent.parent
if str(根) not in sys.path:
    sys.path.insert(0, str(根))
_s = importlib.util.spec_from_file_location("締めの関所_仕事の試験", 根 / "月次" / "締めの関所.py")
関 = importlib.util.module_from_spec(_s)
_s.loader.exec_module(関)

import 月次  # noqa: E402
from 初期設定 import 型の口 as 口  # noqa: E402
from 初期設定 import 答えの表 as 表  # noqa: E402

C, M = "作り物の会社", "2000-01"
日, 版 = "2000-01-25", "v0.0.1"


def _項目の名(仕事):
    return next(it["項目"] for it in 口.項目たち() if 口.項目の仕事(it["項目"]) == 仕事)


def _人(NO):
    return {"NO": NO, "氏名": f"作り物 {NO}", "出勤日数": 20, "締めで足りない物": []}


def _止まり(対象, 鍵, **旗):
    return {"対象": 対象, "問いの鍵": 鍵, "何が": f"作り物: {鍵} が開いている", **旗}


def _締める(止まり):
    問い = 月次._締めの問い(list(止まり), [], C, ["1", "2"])
    return 問い, 関.締める(C, M, [_人("1"), _人("2")], 締めた日=日, パックの版=版, 問い=問い)


def test_計算の問いだけの人は締めで止まらない_締めの問いの人は止まる():
    問い, z = _締める([_止まり("1", "Q-計算", 仕事="計算"), _止まり("2", "Q-締め", 仕事="締め")])
    assert {q["問いの鍵"]: q["仕事"] for q in 問い} == {"Q-計算": "計算", "Q-締め": "締め"}
    assert [r["NO"] for r in z["書く行"]] == ["1"]
    assert [x["NO"] for x in z["止めた人"]] == ["2"]


def test_仕事の決まらない止まりは締めとして渡り止める():
    問い, z = _締める([_止まり("1", "Q-空")])
    assert 問い[0]["仕事"] == "締め"
    assert [x["NO"] for x in z["止めた人"]] == ["1"] and [r["NO"] for r in z["書く行"]] == ["2"]


def _止まる人を差す(monkeypatch, 訳たち):
    t = SimpleNamespace(止まる人=lambda 本, 支給月: 訳たち, 問いの行を読む=lambda 本: [],
                       答えの行を読む=lambda 本: [], _確認範囲=lambda q: [])
    monkeypatch.setattr(月次, "_答えの表", lambda: t)


def test_人ごとの止まりは仕事の違う訳を外し_空の訳はどの仕事でも止める(monkeypatch):
    _止まる人を差す(monkeypatch, {
        "1": [{"問いの鍵": "Q-計算", "項目": "", "有給だけ": False, "仕事": "計算", "何が": "作り物 計算"}],
        "2": [{"問いの鍵": "Q-締め", "項目": "", "有給だけ": False, "仕事": "締め", "何が": "作り物 締め"}],
        "3": [{"問いの鍵": "Q-空", "項目": "", "有給だけ": False, "仕事": "", "何が": "作り物 空"}],
    })
    def 止まる(仕事):
        return sorted(s["対象"] for s in 月次.人ごとの止まり(object(), M, (), ["1", "2", "3"], 仕事=仕事)["止まり"])
    assert 止まる("締め") == ["2", "3"]
    assert 止まる("計算") == ["1", "3"]
    assert 止まる("") == ["1", "2", "3"]
    [s] = [s for s in 月次.人ごとの止まり(object(), M, (), ["1"], 仕事="計算")["止まり"] if s["対象"] == "1"]
    assert s["仕事"] == "計算"


def _問い(*何をたち):
    return {"前提": json.dumps({"振り分けの候補": {"作り物": [{"何を": x} for x in 何をたち]}}, ensure_ascii=False)}


def test_問いの仕事は候補の項目の仕事が1つの時だけ_割れる無い項目でないは空():
    締, 計 = _項目の名("締め"), _項目の名("計算")
    assert 表.問いの仕事(_問い(締)) == "締め"
    assert 表.問いの仕事(_問い(計, 計)) == "計算"
    assert 表.問いの仕事(_問い(締, 計)) == ""
    assert 表.問いの仕事(_問い()) == ""
    assert 表.問いの仕事(_問い("2000-01-05.出勤")) == ""
    assert 表.問いの仕事({"前提": "崩れた"}) == ""
