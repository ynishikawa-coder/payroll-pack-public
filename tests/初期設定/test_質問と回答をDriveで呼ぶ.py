"""初期設定/質問と回答をDriveで呼ぶ: 質問と回答 の口を、表（質問と回答 の全部のタブ）を Drive から読んで足して呼ぶ 1 つの命令。
値は全部作り物（作り物のDrive・作り物の会社）。本物の Drive には触らない。"""
import importlib.util
import io
import json
import sys
from pathlib import Path

根 = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(根))
sys.path.insert(0, str(根 / "tests"))

import drive口  # noqa: E402
from drive口.作り物 import 作り物のDrive  # noqa: E402
from 初期設定 import 型の口  # noqa: E402
from 初期設定 import 質問と回答 as qa  # noqa: E402
import 作り物の顧客ID as 顧客  # noqa: E402
from 作り物のDriveの版 import 版を置く  # noqa: E402

_s = importlib.util.spec_from_file_location("質問と回答をDriveで呼ぶ_試験", 根 / "初期設定" / "質問と回答をDriveで呼ぶ.py")
呼 = importlib.util.module_from_spec(_s)
_s.loader.exec_module(呼)

一覧の頭 = 型の口.見出し("管理表", "会社")
置き場の頭 = 型の口.見出し("管理表", "置き場")


def _行(頭, **値):
    return [値.get(c, "") for c in 頭]


def _事務所():
    """2 つの組（作り物の組・ほかの組）に 1 社ずつ。質問と回答 に両社の問いが 1 つずつ。"""
    d = 作り物のDrive()
    根id = d.根を作る("給与計算")
    設定 = d.シートを作る(根id, 型の口.Driveの名("管理表"),
                     [型の口.タブの名("管理表", t) for t in ("既定", "会社", "置き場")])
    タ = lambda t: 型の口.タブの名("管理表", t)  # noqa: E731
    d.物[設定]["タブ"] = {
        タ("既定"): [["項目", "今の値", "適用開始"]],
        タ("会社"): [一覧の頭, _行(一覧の頭, 顧客ID=顧客.自社, 会社="作り物A", 組="作り物の組"),
                    _行(一覧の頭, 顧客ID=顧客.他社, 会社="作り物B", 組="ほかの組")],
        タ("置き場"): [置き場の頭]}
    版を置く(d, 設定)
    本 = d.シートを作る(根id, qa.ファイル(), [qa.Driveのタブ(t) for t in qa.タブたち])
    頭 = {t: qa.見出し(t) for t in qa.タブたち}
    d.表へ書く(本, drive口.範囲(qa.Driveのタブ("問い"), "A1"), [
        頭["問い"], _行(頭["問い"], 問いの鍵="Q1", 顧客ID=顧客.自社, 問いの文="自社の問い"),
        _行(頭["問い"], 問いの鍵="Q2", 顧客ID=顧客.他社, 問いの文="ほかの組の問い")])
    d.表へ書く(本, drive口.範囲(qa.Driveのタブ("答え"), "A1"), [頭["答え"]])
    d.表へ書く(本, drive口.範囲(qa.Driveのタブ("振り分け"), "A1"), [頭["振り分け"]])
    return d, 根id


def _走る(monkeypatch, capsys, d, argv, 入力):
    monkeypatch.setattr(drive口, "開く", lambda **k: d)
    monkeypatch.setattr(sys, "stdin", io.StringIO(json.dumps(入力, ensure_ascii=False)))
    code = 呼.main(argv)
    return code, capsys.readouterr()


def test_読むは質問と回答の全部のタブを1回のまとめ読みで足す(monkeypatch, capsys):
    d, 根id = _事務所()
    読み = []
    元 = d.表をまとめて読む
    monkeypatch.setattr(d, "表をまとめて読む", lambda *a, **k: 読み.append(a) or 元(*a, **k))
    code, out = _走る(monkeypatch, capsys, d, ["読む", "--根", 根id], {})
    assert code == 0, out.out
    鍵たち = {q["鍵"] for q in json.loads(out.out)["問いたち"]}
    assert 鍵たち == {"Q1", "Q2"} and len(読み) == 1


def test_担当の組を渡せばほかの組の問いを渡さない(monkeypatch, capsys):
    d, 根id = _事務所()
    code, out = _走る(monkeypatch, capsys, d, ["読む", "--根", 根id, "--担当の組", "作り物の組"], {})
    assert code == 0 and {q["鍵"] for q in json.loads(out.out)["問いたち"]} == {"Q1"}


def test_表を渡せば止める(monkeypatch, capsys):
    d, 根id = _事務所()
    code, out = _走る(monkeypatch, capsys, d, ["読む", "--根", 根id], {"表": {}})
    assert code == 2 and "表" in json.loads(out.out)["赤"][0]


def test_根が無ければ止める(monkeypatch, capsys):
    d, _ = _事務所()
    monkeypatch.delenv(drive口.根の変数名の既定, raising=False)
    code, out = _走る(monkeypatch, capsys, d, ["読む"], {})
    assert code == 2 and drive口.根の変数名の既定 in json.loads(out.out)["赤"][0]


def test_口の赤は2で返す(monkeypatch, capsys):
    d, 根id = _事務所()
    code, out = _走る(monkeypatch, capsys, d, ["聞き直しの道", "--根", 根id], {"問いの鍵": "Q9", "選んだ見出し": "x"})
    assert code == 2 and "Q9" in json.loads(out.out)["赤"][0]
