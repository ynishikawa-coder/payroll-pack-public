"""初期設定/Driveから組む: 始める・集める の 必ず の入力を事務所の Drive から組んで呼ぶ 1 つの命令。
値は全部作り物（作り物のDrive・作り物の会社）。本物の Drive には触らない。"""
import importlib.util
import io
import json
import sys
from pathlib import Path

import pytest

根 = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(根))
sys.path.insert(0, str(根 / "tests"))

import drive口  # noqa: E402
from drive口.作り物 import 作り物のDrive  # noqa: E402
from 初期設定 import 型の口  # noqa: E402
from 初期設定 import 質問と回答 as qa  # noqa: E402
import 作り物の顧客ID as 顧客  # noqa: E402
from 作り物のDriveの版 import 版を置く  # noqa: E402
from 始める入力の作り物 import 事務所のルール  # noqa: E402

_s = importlib.util.spec_from_file_location("初期設定_Driveから組む_試験", 根 / "初期設定" / "Driveから組む.py")
組 = importlib.util.module_from_spec(_s)
_s.loader.exec_module(組)

一覧の頭 = 型の口.見出し("管理表", "会社")
置き場の頭 = 型の口.見出し("管理表", "置き場")


def _行(頭, **値):
    return [値.get(c, "") for c in 頭]


def _事務所(問いの本=False):
    """2 つの組（作り物の組・ほかの組）に 1 社ずつの事務所。自社は置き場の行も持つ。"""
    d = 作り物のDrive()
    根id = d.根を作る("給与計算")
    設定 = d.シートを作る(根id, 型の口.Driveの名("管理表"),
                     [型の口.タブの名("管理表", t) for t in ("既定", "会社", "置き場")])
    会社たち = d.フォルダを作る(根id, 型の口.名("会社たち"))
    組id = d.フォルダを作る(会社たち, "作り物の組")
    一覧 = [_行(一覧の頭, 顧客ID=顧客.自社, 会社="作り物A", 組="作り物の組"),
            _行(一覧の頭, 顧客ID=顧客.他社, 会社="作り物B", 組="ほかの組")]
    置き場 = [_行(置き場の頭, 顧客ID=顧客.自社, 会社="作り物A", 組="作り物の組", 物="会社の根", ID=組id),
              _行(置き場の頭, 顧客ID=顧客.他社, 会社="作り物B", 組="ほかの組", 物="会社の根", ID=組id)]
    タ = lambda t: 型の口.タブの名("管理表", t)  # noqa: E731
    d.物[設定]["タブ"] = {タ("既定"): [["項目", "今の値", "適用開始"]], タ("会社"): [一覧の頭, *一覧],
                         タ("置き場"): [置き場の頭, *置き場]}
    版を置く(d, 設定)
    d.ファイルを置く(根id, 型の口.Driveの名("事務所のルール"), 事務所のルール.encode(), "text/markdown")
    if 問いの本:
        本 = d.シートを作る(根id, qa.ファイル(), [qa.Driveのタブ(t) for t in qa.タブたち])
        頭 = {t: qa.見出し(t) for t in qa.タブたち}
        d.表へ書く(本, drive口.範囲(qa.Driveのタブ("問い"), "A1"), [
            頭["問い"], _行(頭["問い"], 問いの鍵="Q1", 顧客ID=顧客.自社, 問いの文="自社の問い"),
            _行(頭["問い"], 問いの鍵="Q2", 顧客ID=顧客.他社, 問いの文="ほかの組の問い")])
        d.表へ書く(本, drive口.範囲(qa.Driveのタブ("答え"), "A1"), [
            頭["答え"], _行(頭["答え"], 問いの鍵="Q1", 回答="自社の答え"), _行(頭["答え"], 問いの鍵="Q2", 回答="ほかの答え")])
        d.表へ書く(本, drive口.範囲(qa.Driveのタブ("振り分け"), "A1"), [頭["振り分け"]])
    return d, 根id


_引数 = {"会社": "作り物の新しい会社", "組": "作り物の組", "最初の支給月": "2099.04支給"}


def test_新しい会社は管理表と事務所のルールから必ずの物を組む():
    d, 根id = _事務所()
    入力 = 組.組む(d, 根id, "始める", _引数, {"今日": "2099-03-01"})
    assert 入力["会社の一覧"] == [["作り物A", 顧客.自社], ["作り物B", 顧客.他社]]
    assert 入力["事務所のルール"] == 事務所のルール
    assert 入力["置き場"][0] == 置き場の頭 and len(入力["置き場"]) == 3
    assert 入力["既にある"] == [] and 入力["支給控除の項目"] == [] and 入力["対応表"] == []
    assert 入力["今日"] == "2099-03-01"
    code, out = 組.答える("始める", 入力)
    assert code in (0, 2) and isinstance(out, dict)
    assert not any("必ず" in str(x) for x in out.get("止めた訳", []))   # 必ず の物は欠けずに渡った


def test_担当の組を渡すとほかの組の会社は名と答えを渡さない():
    d, 根id = _事務所(問いの本=True)
    入力 = 組.組む(d, 根id, "始める", _引数, {}, 担当="作り物の組")
    assert 入力["会社の一覧"] == [["作り物A", 顧客.自社], [f"（ほかの組の会社・{顧客.他社}）", 顧客.他社]]
    assert 入力["置き場"] == [[型の口.顧客IDの列()], [顧客.自社], [顧客.他社]]
    t = 入力["既にある"]
    assert {q.鍵: q.文 for q in t.問いたち} == {"Q1": "自社の問い", "Q2": ""}
    assert [a.回答 for a in t.答えたち] == ["自社の答え"]


def test_担当の組と合わなければ答えずに3():
    d, 根id = _事務所()
    with pytest.raises(組._断る):
        組.組む(d, 根id, "始める", {**_引数, "組": "ほかの組"}, {}, 担当="作り物の組")


def test_標準入力に必ずの物を渡せば止める():
    d, 根id = _事務所()
    with pytest.raises(組._止める, match="任意"):
        組.組む(d, 根id, "始める", _引数, {"会社の一覧": []})


def test_在る会社の組が違えば止める():
    d, 根id = _事務所()
    with pytest.raises(組._止める, match="組"):
        組.組む(d, 根id, "集める", {**_引数, "会社": "作り物A", "組": "ほかの組"}, {})


def _走る(monkeypatch, capsys, d, argv, stdin="{}"):
    monkeypatch.setattr(drive口, "開く", lambda **k: d)
    monkeypatch.setattr(sys, "stdin", io.StringIO(stdin))
    code = 組.main(argv)
    return code, capsys.readouterr()


def test_命令は答えのJSONを出し担当と合わなければ何も出さない(monkeypatch, capsys):
    d, 根id = _事務所()
    基 = ["始める", "--会社", "作り物の新しい会社", "--最初の支給月", "2099.04支給", "--根", 根id]
    code, out = _走る(monkeypatch, capsys, d, [*基, "--組", "作り物の組"], json.dumps({"今日": "2099-03-01"}))
    assert code in (0, 2) and isinstance(json.loads(out.out), dict)
    code, out = _走る(monkeypatch, capsys, d, [*基, "--組", "ほかの組", "--担当の組", "作り物の組"])
    assert code == 3 and out.out == ""


def test_根が無ければ止める(monkeypatch, capsys):
    monkeypatch.delenv(drive口.根の変数名の既定, raising=False)
    code, out = _走る(monkeypatch, capsys, 作り物のDrive(),
                    ["始める", "--会社", "x", "--組", "y", "--最初の支給月", "2099.04支給"])
    assert code == 2 and json.loads(out.out)["止める"] is True


def _タブを消す(d, タブたち=("置き場", "会社", "既定")):
    """管理表から 置き場・会社・既定（既定は版の印も持つ）のタブを消す（形が違う管理表）。"""
    名たち = [型の口.タブの名("管理表", t) for t in タブたち]
    for 物 in d.物.values():
        タブ = 物.get("タブ") or {}
        if 型の口.タブの名("管理表", "会社") in タブ:
            for 名 in 名たち:
                タブ.pop(名, None)


def _部品が無い(**k):
    raise ModuleNotFoundError("作り物の部品が無い", name="作り物の部品")


@pytest.mark.parametrize("壊す, 段, 型", [
    ("部品", "Drive を開く", "ModuleNotFoundError（部品 作り物の部品）"),
    ("タブ", "Drive から組む", "版が違う"),          # 既定が無い＝版の印が読めない
    ("会社のタブ", "Drive から組む", "引けない"),
])
def test_担当の窓で読む所で止まれば合わないと言わず段と型を言って2(monkeypatch, capsys, 壊す, 段, 型):
    d, 根id = _事務所()
    基 = ["集める", "--会社", 顧客.自社, "--組", "作り物の組", "--最初の支給月", "2099.04支給", "--根", 根id,
         "--担当の組", "作り物の組"]
    if 壊す == "タブ":
        _タブを消す(d)
    if 壊す == "会社のタブ":
        _タブを消す(d, ("置き場", "会社"))
    if 壊す == "部品":
        monkeypatch.setattr(sys, "stdin", io.StringIO("{}"))
        monkeypatch.setattr(drive口, "開く", _部品が無い)
        code, out = 組.main(基), capsys.readouterr()
    else:
        code, out = _走る(monkeypatch, capsys, d, 基)
    assert code == 2, (code, out)
    訳 = " ".join(json.loads(out.out)["止めた訳"])
    assert f"{段} で止まった: " in 訳 and 型 in 訳, 訳
    assert "合わない" not in 訳 + out.err and "作り物A" not in 訳 and "作り物B" not in 訳
