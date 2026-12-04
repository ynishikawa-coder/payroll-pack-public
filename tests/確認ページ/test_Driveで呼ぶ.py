"""確認ページ/Driveで呼ぶ: 確認ページ.py の 作る・貼り戻し・管理表の行 を Drive の正本を足して呼ぶ 1 つの命令。
値は全部作り物（作り物のDrive・作り物の会社）。本物の Drive には触らない。"""
import importlib.util
import io
import json
import sys

import pytest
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

_s = importlib.util.spec_from_file_location("確認ページ_Driveで呼ぶ_試験", 根 / "確認ページ" / "Driveで呼ぶ.py")
呼 = importlib.util.module_from_spec(_s)
_s.loader.exec_module(呼)

一覧の頭 = 型の口.見出し("管理表", "会社")
置き場の頭 = 型の口.見出し("管理表", "置き場")


def _行(頭, **値):
    return [値.get(c, "") for c in 頭]


def _事務所(Q1の状態: str = ""):
    """2 つの組（作り物の組・ほかの組）に 1 社ずつ。質問と回答 に両社の問いが 1 つずつ。"""
    d = 作り物のDrive()
    根id = d.根を作る("給与計算")
    設定 = d.シートを作る(根id, 型の口.Driveの名("管理表"),
                     [型の口.タブの名("管理表", t) for t in ("既定", "会社", "置き場")])
    会社たち = d.フォルダを作る(根id, 型の口.名("会社たち"))
    組id = d.フォルダを作る(会社たち, "作り物の組")
    タ = lambda t: 型の口.タブの名("管理表", t)  # noqa: E731
    d.物[設定]["タブ"] = {
        タ("既定"): [["項目", "今の値", "適用開始"]],
        タ("会社"): [一覧の頭, _行(一覧の頭, 顧客ID=顧客.自社, 会社="作り物A", 組="作り物の組"),
                    _行(一覧の頭, 顧客ID=顧客.他社, 会社="作り物B", 組="ほかの組")],
        タ("置き場"): [置き場の頭, _行(置き場の頭, 顧客ID=顧客.自社, 会社="作り物A", 組="作り物の組", 物="会社の根", ID=組id),
                      _行(置き場の頭, 顧客ID=顧客.他社, 会社="作り物B", 組="ほかの組", 物="会社の根", ID=組id)]}
    版を置く(d, 設定)
    本 = d.シートを作る(根id, qa.ファイル(), [qa.Driveのタブ(t) for t in qa.タブたち])
    頭 = {t: qa.見出し(t) for t in qa.タブたち}
    d.表へ書く(本, drive口.範囲(qa.Driveのタブ("問い"), "A1"), [
        頭["問い"], _行(頭["問い"], 問いの鍵="Q1", 顧客ID=顧客.自社, 問いの文="自社の問い", 状態=Q1の状態),
        _行(頭["問い"], 問いの鍵="Q2", 顧客ID=顧客.他社, 問いの文="ほかの組の問い")])
    d.表へ書く(本, drive口.範囲(qa.Driveのタブ("答え"), "A1"), [頭["答え"]])
    d.表へ書く(本, drive口.範囲(qa.Driveのタブ("振り分け"), "A1"), [頭["振り分け"]])
    return d, 根id


def _走る(monkeypatch, capsys, d, argv, 入力):
    monkeypatch.setattr(drive口, "開く", lambda **k: d)
    monkeypatch.setattr(sys, "stdin", io.StringIO(json.dumps(入力, ensure_ascii=False)))
    code = 呼.main(argv)
    return code, capsys.readouterr()


_管理表の行 = {"会社": "作り物A", "支給月": "2099.04支給", "用": "毎月", "何のための質問か": "締め日", "問いの数": 1,
              "URL": "https://例/1", "載せた日": "2099-04-01"}


def test_管理表の行は管理表の会社のタブを足して呼ぶ(monkeypatch, capsys):
    d, 根id = _事務所()
    code, out = _走る(monkeypatch, capsys, d, ["管理表の行", "--根", 根id], _管理表の行)
    assert code == 0 and json.loads(out.out)["顧客ID"] == 顧客.自社


def test_管理表の行は担当の組と違う会社なら答えずに3(monkeypatch, capsys):
    d, 根id = _事務所()
    code, out = _走る(monkeypatch, capsys, d, ["管理表の行", "--根", 根id, "--担当の組", "作り物の組"], _管理表の行)
    assert code == 0
    code, out = _走る(monkeypatch, capsys, d, ["管理表の行", "--根", 根id, "--担当の組", "作り物の組"],
                    {**_管理表の行, "会社": "作り物B"})
    assert code == 3 and out.out == ""


def test_Driveから足す物を渡せば止める(monkeypatch, capsys):
    d, 根id = _事務所()
    code, out = _走る(monkeypatch, capsys, d, ["管理表の行", "--根", 根id], {**_管理表の行, "会社の一覧": []})
    assert code == 2 and "会社の一覧" in json.loads(out.out)["赤"][0]
    code, out = _走る(monkeypatch, capsys, d, ["貼り戻し", "--根", 根id], {"格子たち": {}})
    assert code == 2 and "格子たち" in json.loads(out.out)["赤"][0]


def test_貼り戻しは質問と回答の全部のタブを足す():
    d, 根id = _事務所()
    入力 = 呼.足す(d, 根id, "貼り戻し", {"問い": [{"問いの鍵": "Q1"}]}, "作り物の組")
    assert set(入力["格子たち"]) == {qa.Driveのタブ(t) for t in qa.タブたち}


def test_貼り戻しは担当の組の外の問いや無い問いを含めば断る():
    d, 根id = _事務所()
    for 問い in ([{"問いの鍵": "Q2"}], [{"問いの鍵": "Q1"}, {"問いの鍵": "Q9"}], []):
        try:
            呼.足す(d, 根id, "貼り戻し", {"問い": 問い}, "作り物の組")
        except 呼._断る:
            continue
        raise AssertionError(f"断らなかった: {問い}")


def test_作るは担当の組と違えば3でDriveを読まない(monkeypatch, capsys):
    def 開かない(**k):
        raise AssertionError("作る で Drive を開いた")
    monkeypatch.setattr(drive口, "開く", 開かない)
    monkeypatch.setattr(sys, "stdin", io.StringIO(json.dumps({"組": "ほかの組"}, ensure_ascii=False)))
    assert 呼.main(["作る", "--担当の組", "作り物の組"]) == 3 and capsys.readouterr().out == ""


def test_html_を置くはhtmlをfileへ替える(tmp_path):
    答え = {"html": "<p>上</p>", "下書きの名": "10_会社/作り物の組/確認ページ_v1.html"}
    out = 呼.html_を置く(答え, tmp_path)
    assert "html" not in out and Path(out["html_file"]).name == "確認ページ_v1.html"
    assert (tmp_path / "確認ページ_v1.html").read_text(encoding="utf-8") == "<p>上</p>"
    assert 呼.html_を置く({"html": "<p>x</p>"}, tmp_path)["html_file"].endswith("確認ページ.html")
    assert 呼.html_を置く({"赤": ["x"], "html": None}, tmp_path) == {"赤": ["x"], "html": None}   # 赤の時は書かない


def test_根が無ければ止める(monkeypatch, capsys):
    monkeypatch.delenv(drive口.根の変数名の既定, raising=False)
    code, out = _走る(monkeypatch, capsys, 作り物のDrive(), ["管理表の行"], _管理表の行)
    assert code == 2 and "根" in json.loads(out.out)["赤"][0]


def test_貼り戻しは担当の組の会社の行だけを芯へ渡す():
    d, 根id = _事務所()
    入力 = 呼.足す(d, 根id, "貼り戻し", {"問い": [{"問いの鍵": "Q1"}]}, "作り物の組")
    問い = 入力["格子たち"][qa.Driveのタブ("問い")]
    assert len(問い) == 3 and "Q1" in 問い[1] and not any(問い[2])   # 行の番号は保つ・ほかの組の行は空
    入力 = 呼.足す(d, 根id, "貼り戻し", {"問い": [{"問いの鍵": "Q1"}]})
    assert "Q2" in 入力["格子たち"][qa.Driveのタブ("問い")][2]      # 担当を渡さなければ今までどおり全部


def test_貼り戻しは担当の組なら芯にほかの組の問いを見せない(monkeypatch, capsys):
    """答えにほかの組の問いの鍵があっても、芯の表にその問いが無い＝芯は「問い に無い鍵」で赤にし書く手順を出せない。"""
    d, 根id = _事務所()
    見た, 本の芯 = [], 呼._頁()

    class 芯:
        _鍵 = staticmethod(本の芯._鍵)

        @staticmethod
        def _口(名, 入力):
            見た.append(入力)
            return {"赤": ["作り物の芯"]}
    monkeypatch.setattr(呼, "_頁", lambda: 芯)
    code, out = _走る(monkeypatch, capsys, d, ["貼り戻し", "--根", 根id, "--担当の組", "作り物の組"],
                    {"問い": [{"問いの鍵": "Q1"}], "答え": {"answers": {"Q2": ["作り物の答え"]}}})
    assert len(見た) == 1
    格子 = json.dumps(見た[0]["格子たち"], ensure_ascii=False)
    assert "Q1" in 格子 and "Q2" not in 格子 and "ほかの組の問い" not in 格子


def test_管理表の行は担当の組の外なら入力が赤でも3で芯を呼ばない(monkeypatch, capsys):
    d, 根id = _事務所()
    呼んだ, 本の芯 = [], 呼._頁()

    class 芯:
        _鍵 = staticmethod(本の芯._鍵)

        @staticmethod
        def _口(名, 入力):
            呼んだ.append(入力["会社"])
            return {"赤": ["作り物の芯"]}
    monkeypatch.setattr(呼, "_頁", lambda: 芯)
    for 会社 in ("作り物B", 顧客.他社, "無い会社", ""):
        code, out = _走る(monkeypatch, capsys, d, ["管理表の行", "--根", 根id, "--担当の組", "作り物の組"],
                        {"会社": 会社, "支給月": "壊れた月"})
        assert code == 3 and out.out == "", 会社
    assert 呼んだ == []
    code, out = _走る(monkeypatch, capsys, d, ["管理表の行", "--根", 根id, "--担当の組", "作り物の組"],
                    {"会社": "作り物A", "支給月": "壊れた月"})
    assert code == 2 and 呼んだ == ["作り物A"]   # 組の中の会社は芯へ渡り、芯の赤がそのまま出る


def test_管理表の行は担当の組の会社の一覧だけを芯へ渡す():
    d, 根id = _事務所()
    入力 = 呼.足す(d, 根id, "管理表の行", dict(_管理表の行), "作り物の組")
    assert [r[一覧の頭.index(型の口.顧客IDの列())] for r in 入力["会社の一覧"][1:]] == [顧客.自社]


def _部品が無い(**k):
    raise ModuleNotFoundError("作り物の部品が無い", name="作り物の部品")


@pytest.mark.parametrize("壊す, 段, 型", [
    ("部品", "Drive を開く", "ModuleNotFoundError（部品 作り物の部品）"),
    ("既定 会社 置き場", "Drive から読む", "版が違う"),   # 既定が無い＝版の印が読めない
    ("会社 置き場", "Drive から読む", "引けない"),
])
def test_管理表の行は担当の窓で読む所で止まれば合わないと言わず段と型を言って2(monkeypatch, capsys, 壊す, 段, 型):
    d, 根id = _事務所()
    if 壊す != "部品":   # 管理表の 置き場・会社・既定 のタブが無い（形が違う管理表）
        タブ = next(物["タブ"] for 物 in d.物.values() if 型の口.タブの名("管理表", "会社") in (物.get("タブ") or {}))
        for t in 壊す.split():
            タブ.pop(型の口.タブの名("管理表", t))
    code, out = _走る(monkeypatch, capsys, d, ["管理表の行", "--根", 根id, "--担当の組", "作り物の組"], _管理表の行)
    if 壊す == "部品":
        monkeypatch.setattr(drive口, "開く", _部品が無い)
        monkeypatch.setattr(sys, "stdin", io.StringIO(json.dumps(_管理表の行, ensure_ascii=False)))
        code, out = 呼.main(["管理表の行", "--根", 根id, "--担当の組", "作り物の組"]), capsys.readouterr()
    assert code == 2, (code, out)
    赤 = " ".join(json.loads(out.out)["赤"])
    assert f"{段} で止まった: " in 赤 and 型 in 赤, 赤
    assert "合わない" not in 赤 + out.err and "作り物A" not in 赤 and "作り物B" not in 赤


def test_作るは質問と回答の全部のタブを表に足し_担当の組ならその組の会社の行だけにする():
    d, 根id = _事務所()
    入力 = 呼.足す(d, 根id, "作る", {"顧客ID": 顧客.自社, "組": "作り物の組"}, "作り物の組")
    assert set(入力["表"]) == {qa.Driveのタブ(t) for t in qa.タブたち}
    問い = json.dumps(入力["表"][qa.Driveのタブ("問い")], ensure_ascii=False)
    assert "Q1" in 問い and "Q2" not in 問い and "ほかの組の問い" not in 問い
    入力 = 呼.足す(d, 根id, "作る", {"顧客ID": 顧客.自社})
    assert "Q2" in json.dumps(入力["表"][qa.Driveのタブ("問い")], ensure_ascii=False)   # 担当を渡さなければ全部


def test_作るは担当の組の外の顧客IDなら答えずに断る():
    d, 根id = _事務所()
    with pytest.raises(呼._断る):
        呼.足す(d, 根id, "作る", {"顧客ID": 顧客.他社, "組": "作り物の組"}, "作り物の組")


def test_作るは顧客IDが無ければDriveを開かずに2(monkeypatch, capsys):
    def 開かない(**k):
        raise AssertionError("顧客ID の無い 作る で Drive を開いた")
    monkeypatch.setattr(drive口, "開く", 開かない)
    monkeypatch.setattr(sys, "stdin", io.StringIO(json.dumps({"組": "作り物の組"}, ensure_ascii=False)))
    assert 呼.main(["作る", "--根", "作り物の根", "--担当の組", "作り物の組"]) == 2
    assert "顧客ID" in json.loads(capsys.readouterr().out)["赤"][0]


def test_作るは前提の無い開いた問いがあれば名指しの赤でページを作らない(monkeypatch, capsys):
    d, 根id = _事務所(Q1の状態=qa.まだ聞いていない)   # 前提の列が空＝前の版で足した問い
    code, out = _走る(monkeypatch, capsys, d, ["作る", "--根", 根id, "--担当の組", "作り物の組"],
                    {"顧客ID": 顧客.自社, "組": "作り物の組", "問い": [], "支給月": "2099.04支給", "用": "毎月",
                     "履歴にある名": [], "今ある名": [], "読んだ資料": []})
    assert code == 2, out
    赤 = " ".join(json.loads(out.out)["赤"])
    assert "Q1" in 赤 and "Q2" not in 赤 and not json.loads(out.out).get("html")
