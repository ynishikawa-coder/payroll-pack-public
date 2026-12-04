"""道具/項目の仕事を埋める.py の試験: 仕事 の空の行を書く先から 1 つに決まる時だけ埋め、決まらない行は推さず問いに並べる。
値は全部作り物の項目（作り物.*）。本物の 初期設定/項目.json は問いが 0 で、乾いた回しは書かない。"""
import json
import sys
from pathlib import Path

import pytest

根 = Path(__file__).resolve().parents[2]
if str(根) not in sys.path:
    sys.path.insert(0, str(根))
if str(根 / "道具") not in sys.path:
    sys.path.insert(0, str(根 / "道具"))
import 項目の仕事を埋める as 埋  # noqa: E402


def _行(名, 仕事="", 書く先=()):
    return {"項目": 名, "仕事": 仕事, "書く先": list(書く先)}


@pytest.mark.parametrize("書く先, 後", [
    (["2_マスタ/計算のルール"], "計算"),
    (["その月だけの指示"], "計算"),
    (["確定した勤怠の日"], "締め"),
    (["2_マスタ/締めのルール", "管理表/既定"], "締め"),
])
def test_空の仕事は書く先から1つに決まれば埋める(書く先, 後):
    表, 問いたち = 埋.振り分ける([_行("作り物.a", 書く先=書く先)])
    assert 問いたち == [] and 表[0]["後"] == 後 and 表[0]["どう"] == 埋.埋めた


@pytest.mark.parametrize("行, 訳", [
    (_行("作り物.a"), "書く先が無い"),
    (_行("作り物.a", 書く先=["管理表/既定"]), "書く先から仕事が決まらない"),
    (_行("作り物.a", 書く先=["2_マスタ/計算のルール", "2_マスタ/締めのルール"]), "書く先が食い違う"),
    (_行("作り物.a", "締め", ["2_マスタ/計算のルール"]), "食い違う"),
    (_行("作り物.a", "作り物", ["2_マスタ/計算のルール"]), "どれでもない"),
])
def test_決まらない行は推さずに問いに並べ値を変えない(行, 訳):
    表, 問いたち = 埋.振り分ける([行])
    (q,) = 問いたち
    assert set(q) == {"項目", "訳", "書く先", "問い"} and 訳 in q["訳"]
    assert q["項目"] == "作り物.a" and q["書く先"] == 行["書く先"] and q["問い"] == 埋.問いの文
    assert 表[0]["どう"] == 埋.問い and 表[0]["後"] == 行["仕事"]


def test_在る仕事は書き換えない():
    表, 問いたち = 埋.振り分ける([_行("作り物.a", "締め", ["2_マスタ/締めのルール"]), _行("作り物.b", "計算", ["管理表/既定"])])
    assert 問いたち == [] and [(r["後"], r["どう"]) for r in 表] == [("締め", 埋.合う), ("計算", 埋.決まらない)]


def _書いた(道, 行たち):
    道.write_text(json.dumps({"説明": "作り物", "項目": 行たち}, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    return 道


def test_当てるで埋めた行だけ書き_問いが残れば3(tmp_path, capsys):
    行たち = [_行("作り物.a", 書く先=["2_マスタ/計算のルール"]), _行("作り物.b"), _行("作り物.c", "締め", ["確定した勤怠の日"])]
    道 = _書いた(tmp_path / "項目.json", 行たち)
    assert 埋.main(["--項目", str(道)]) == 3
    assert json.loads(道.read_text(encoding="utf-8"))["項目"] == 行たち   # 乾いた回しは書かない
    assert 埋.main(["--当てる", "--項目", str(道)]) == 3
    後 = json.loads(道.read_text(encoding="utf-8"))
    assert 後["説明"] == "作り物" and [it["仕事"] for it in 後["項目"]] == ["計算", "", "締め"]
    assert "作り物.b: 書く先が無い" in capsys.readouterr().out
    別 = _書いた(tmp_path / "別.json", [_行("作り物.a", 書く先=["確定した勤怠の日"])])
    assert 埋.main(["--当てる", "--項目", str(別)]) == 0


def test_本物の項目は問いが無く乾いた回しで変わらない(capsys):
    前 = 埋.項目の道.read_bytes()
    assert 埋.main([]) == 0
    assert 埋.項目の道.read_bytes() == 前 and "問い 0" in capsys.readouterr().out
