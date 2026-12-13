"""配る前の照らし（土台の check.mjs・前の答えつき）の命令は、どの dir から打っても同じ値の表（パックの根の config/skill-values.json）で
照らす。check.mjs は値の表を明示されないと ページの dir → 今の dir の上へ探すので、打つ dir でなぜ聞くかの文が変わっていた。
命令を組む関数を直に呼ぶ（node も Drive も使わない）。
"""
from pathlib import Path

import pytest

from tests.確認ページ.test_確認ページ import 口   # 同じ読み方の 1 か所（確認ページ/ は package でない）

根 = Path(口.__file__).resolve().parents[1]
値の表 = str(根 / "config" / "skill-values.json")
表 = {"values": "/どこか/別の/config/skill-values.json", "env": {"PAYROLL_QA_ROWS": "/置いた所/表.json", "PAYROLL_QA_COMPANY": "顧客の印"}}


def _値(argv: list[str], 旗: str) -> str:
    return argv[argv.index(旗) + 1]


@pytest.mark.parametrize("打つ所", ["根", "ページの所", "ほか"])
def test_どこから打っても値の表はパックの根の1つ(tmp_path, monkeypatch, 打つ所):
    ページの所 = tmp_path / "ページ"
    ページの所.mkdir()
    (ページの所 / "確認.html").write_text("", encoding="utf-8")
    monkeypatch.chdir({"根": 根, "ページの所": ページの所, "ほか": tmp_path}[打つ所])
    命令 = 口.土台の検査の命令(str(ページの所 / "確認.html"), 表, 道具="/道具/check.mjs")
    assert _値(命令["argv"], "--values") == 値の表   # 表の values（別の所）も今の dir も使わない
    assert "--run-prior" in 命令["argv"] and "--json" in 命令["argv"]
    assert 命令["cwd"] == str(根)
    assert 命令["argv"][2] == str((ページの所 / "確認.html").resolve())


def test_相対のpathは打った所で読み_絶対にして渡す(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    命令 = 口.土台の検査の命令("確認.html", 表, 道具="/道具/check.mjs")
    assert 命令["argv"][2] == str(tmp_path.resolve() / "確認.html")   # cwd が根に替わっても同じ file を指す


def test_前の答えの変数は表のenvの2つだけを渡す():
    assert 口.土台の検査の命令("/x/確認.html", 表, 道具="/道具/check.mjs")["env"] == 表["env"]
    顧客ID無し = {"env": {"PAYROLL_QA_ROWS": "/置いた所/表.json"}}
    assert 口.土台の検査の命令("/x/確認.html", 顧客ID無し, 道具="/道具/check.mjs")["env"] == 顧客ID無し["env"]


@pytest.mark.parametrize("表の形", [None, {}, {"env": {}}, {"env": {"PAYROLL_QA_ROWS": " "}}, {"PAYROLL_QA_ROWS": "/表.json"}])
def test_前の答えの表が無ければ止める(表の形):
    with pytest.raises(ValueError, match="PAYROLL_QA_ROWS"):
        口.土台の検査の命令("/x/確認.html", 表の形, 道具="/道具/check.mjs")


def test_知らない変数は止める():
    with pytest.raises(ValueError, match="知らない変数"):
        口.土台の検査の命令("/x/確認.html", {"env": {**表["env"], "PAYROLL_QA_MONTH": "2099.04"}}, 道具="/道具/check.mjs")


def test_fileが無ければ止める():
    with pytest.raises(ValueError, match="file"):
        口.土台の検査の命令("", 表, 道具="/道具/check.mjs")


def test_窓が打つ口に土台の検査がある():
    assert "土台の検査" in 口.口たち


def test_表はfileのpathでも受ける(tmp_path):
    import json
    f = tmp_path / "表.json"
    f.write_text(json.dumps(表, ensure_ascii=False), encoding="utf-8")
    assert 口.土台の検査の命令("/x/確認.html", str(f), 道具="/道具/check.mjs")["env"] == 表["env"]
    with pytest.raises(ValueError, match="読めない"):
        口.土台の検査の命令("/x/確認.html", str(tmp_path / "無い.json"), 道具="/道具/check.mjs")
