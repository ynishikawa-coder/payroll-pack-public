"""道具/寄せ/直し/ の 11-30 の寄せの手順 3 本（名の寄せ・日付の寄せ・重なり）が、在る直しの記録と同じ鍵で読め、
控えを最初に取る（q11）手順を持ち、顧客の値（顧客ID・社員ID・問いの番号・行の番号）を持たないこと。
日付の寄せは本物の道（道具/移しの点検.py の案 → 芯/支給月の字・初期設定/段の解決.py の読み手）を作り物の値で通して確かめる。"""
import importlib.util
import json
import re
from pathlib import Path

根 = Path(__file__).resolve().parents[2]
直し = 根 / "道具" / "寄せ" / "直し"
名たち = ["20261130-名の寄せ.json", "20261130-日付の寄せ.json", "20261130-重なり.json"]
在る鍵 = {"部品", "当たる", "なぜ", "操作"}   # 20261130-問いの宛先.json などと同じ（番号は書かない）
顧客の形 = re.compile(r"\bC\d{4}\b|\bE\d{5}\b|Q\d{4}[.\d]|\b\d{4}\s*行|行\s*\d{3,}")


def _読む(名):
    return json.loads((直し / 名).read_text(encoding="utf-8"))


def test_4本は在る直しの記録と同じ鍵で読める():
    for 名 in 名たち:
        d = _読む(名)
        assert 在る鍵 <= d.keys() and "版" not in d and "前の版" not in d, 名
        assert d["操作"] and all({"手", "何を"} <= o.keys() for o in d["操作"]), 名


def test_控えを取ってから直し_当てるのは了承の後():
    for 名 in 名たち:
        手 = [o["手"] for o in _読む(名)["操作"]]
        assert 手[0] == "控え" and 手.index("了承") < 手.index("当てる"), 名


def test_顧客の値を持たない():
    for 名 in 名たち:
        字 = (直し / 名).read_text(encoding="utf-8")
        assert not 顧客の形.search(字), (名, 顧客の形.search(字))


def _移しの点検の試験():
    """作り物の事務所を組む口は tests/作り物/test_作り物_移しの点検.py の 1 か所（写さずに借りる）。"""
    spec = importlib.util.spec_from_file_location("移しの点検の試験", 根 / "tests" / "作り物" / "test_作り物_移しの点検.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def test_日付の寄せは字の決まりを写さず点検の案を当てる():
    寄せ = next(o for o in _読む("20261130-日付の寄せ.json")["操作"] if o["手"] == "寄せる")
    assert "移しの点検" in 寄せ["何を"] and "^" not in 寄せ["何を"] and "形" not in 寄せ


def test_日付の寄せを当てた後の字を本物の読み手が読む():
    from 初期設定 import 段の解決
    from 芯 import 支給月の字
    t = _移しの点検の試験()
    行 = dict(顧客ID=t.顧客.自社, 社員ID="1", 項目="社保.加入", 確かめ="確認済")
    前 = t._点検(月の表=("2099.03支給（2月分）",), 変更=[dict(行, 適用支給月="2099-03")])
    案 = [x["値"] for x in 前[t.顧客.自社]["書く物"] if x.get("列") == "適用支給月"]
    assert 案 == ["2099.03支給"]                                # 寄せる＝点検の案（マスタの行は殻の字。6 桁は管理表の字）
    後 = t._点検(月の表=("2099.03支給（2月分）",), 変更=[dict(行, 適用支給月=案[0])])
    assert "適用支給月の字" not in t._種(後)                     # 確かめ＝赤が 0
    assert 支給月の字.読む(案[0]) == (2099, 3)
    assert 段の解決.値の源の記録([dict(行, 適用支給月=案[0], 値="1")], "社保.加入") is not None   # 黙って外さない


def test_重なりは残す行を確認済にする():   # q18
    assert any("確認済" in o["何を"] for o in _読む("20261130-重なり.json")["操作"])
