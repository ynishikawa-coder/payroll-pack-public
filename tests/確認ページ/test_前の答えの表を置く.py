"""確認ページ/前の答えの表を置く: 前の答えの照らしが読む 質問と回答 の表を Drive から読んで置く命令。
値は全部作り物（作り物のDrive・作り物の会社）。本物の Drive には触らない。"""
import importlib.util
import json
import sys
from pathlib import Path

根 = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(根))
sys.path.insert(0, str(根 / "tests"))

import drive口  # noqa: E402
from 初期設定 import 質問と回答 as qa  # noqa: E402
import 作り物の顧客ID as 顧客  # noqa: E402


def _読み込む(名, 道):
    s = importlib.util.spec_from_file_location(名, 道)
    m = importlib.util.module_from_spec(s)
    s.loader.exec_module(m)
    return m


置 = _読み込む("確認ページ_前の答えの表を置く_試験", 根 / "確認ページ" / "前の答えの表を置く.py")
_事務所 = _読み込む("確認ページ_Driveで呼ぶ_試験の事務所", Path(__file__).parent / "test_Driveで呼ぶ.py")._事務所


def _走る(monkeypatch, capsys, d, argv):
    monkeypatch.setattr(drive口, "開く", lambda **k: d)
    code = 置.main(argv)
    return code, capsys.readouterr()


def test_質問と回答の全部のタブを表に置き値の表と環境を出す(monkeypatch, capsys, tmp_path):
    d, 根id = _事務所()
    code, out = _走る(monkeypatch, capsys, d, ["--会社", "作り物A", "--置く所", str(tmp_path), "--根", 根id])
    assert code == 0, out.err
    o = json.loads(out.out)
    assert o["env"]["PAYROLL_QA_COMPANY"] == 顧客.自社
    assert Path(o["values"]).name == "skill-values.json" and Path(o["values"]).is_file()
    表 = json.loads(Path(o["env"]["PAYROLL_QA_ROWS"]).read_text(encoding="utf-8"))
    assert set(表) == {qa.Driveのタブ(t) for t in qa.タブたち}
    問い = 表[qa.Driveのタブ("問い")]
    assert len(問い) == 3 and {"Q1", "Q2"} <= {v for r in 問い[1:] for v in r}
    assert "作り物A" not in out.out and "作り物A" not in out.err


def test_担当の組と合わなければ読まずに3で何も出さない(monkeypatch, capsys, tmp_path):
    d, 根id = _事務所()
    code, out = _走る(monkeypatch, capsys, d, ["--会社", 顧客.他社, "--置く所", str(tmp_path), "--根", 根id,
                                            "--担当の組", "作り物の組"])
    assert code == 3 and out.out == "" and not any(tmp_path.iterdir())
    code, out = _走る(monkeypatch, capsys, d, ["--会社", 顧客.自社, "--置く所", str(tmp_path), "--根", 根id,
                                            "--担当の組", "作り物の組"])
    assert code == 0


def test_引けない会社と根の無いのは2で止める(monkeypatch, capsys, tmp_path):
    d, 根id = _事務所()
    code, out = _走る(monkeypatch, capsys, d, ["--会社", "無い会社", "--置く所", str(tmp_path), "--根", 根id])
    assert code == 2 and out.out == "" and "無い会社" not in out.err
    monkeypatch.delenv(drive口.根の変数名の既定, raising=False)
    code, out = _走る(monkeypatch, capsys, d, ["--会社", "作り物A", "--置く所", str(tmp_path)])
    assert code == 2 and out.out == ""


def test_担当の組を渡せば表はその組の会社の行だけ(monkeypatch, capsys, tmp_path):
    d, 根id = _事務所()
    code, out = _走る(monkeypatch, capsys, d, ["--会社", 顧客.自社, "--置く所", str(tmp_path), "--根", 根id,
                                            "--担当の組", "作り物の組"])
    assert code == 0, out.err
    表 = Path(json.loads(out.out)["env"]["PAYROLL_QA_ROWS"]).read_text(encoding="utf-8")
    assert "Q1" in 表 and "Q2" not in 表 and "ほかの組の問い" not in 表 and 顧客.他社 not in 表
