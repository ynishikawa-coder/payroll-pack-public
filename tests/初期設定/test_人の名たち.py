"""初期設定/人の名たち: 組の会社の社員の名を事務所の Drive から読み、公開の検査の置かない語の表（1 行 1 語）で出す命令。
値は全部作り物（作り物のDrive・作り物の会社・作り物の名）。本物の Drive には触らない。"""
import importlib.util
import io
import sys
from pathlib import Path

import pytest

根 = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(根))
sys.path.insert(0, str(根 / "tests"))

import drive口  # noqa: E402
from drive口.作り物 import 作り物のDrive  # noqa: E402
from 初期設定 import 型の口  # noqa: E402
import 作り物の顧客ID as 顧客  # noqa: E402
from 作り物のDriveの版 import 版を置く  # noqa: E402

_s = importlib.util.spec_from_file_location("初期設定_人の名たち_試験", 根 / "初期設定" / "人の名たち.py")
名 = importlib.util.module_from_spec(_s)
_s.loader.exec_module(名)

マ = 型の口.名("マスタ")
一覧の頭 = 型の口.見出し("管理表", "会社")
置き場の頭 = 型の口.見出し("管理表", "置き場")
社員の頭 = [*型の口.Driveの見出し(マ, "社員"), "別名"]   # 型に無い列（事務所が足した列）も在れば読む
変更の頭 = 型の口.Driveの見出し(マ, "変更の記録")


def _行(頭, **値):
    return [値.get(c, "") for c in 頭]


def _事務所(自社の状態="", 自社の台帳=True, 自社の社員=True, 履歴=None):
    """2 つの組（作り物の組・ほかの組）に 1 社ずつの事務所。履歴＝作り物の組の 9_履歴 に置く前の形 {名: {タブ: 格子}}。"""
    d = 作り物のDrive()
    根id = d.根を作る("給与計算")
    設定 = d.シートを作る(根id, 型の口.Driveの名("管理表"),
                     [型の口.タブの名("管理表", t) for t in ("既定", "会社", "置き場")])
    会社たち = d.フォルダを作る(根id, 型の口.名("会社たち"))
    組id = d.フォルダを作る(会社たち, "作り物の組")
    他id = d.フォルダを作る(会社たち, "ほかの組")
    一覧 = [_行(一覧の頭, 顧客ID=顧客.自社, 会社="作り物A", 組="作り物の組", 状態=自社の状態),
            _行(一覧の頭, 顧客ID=顧客.他社, 会社="作り物B", 組="ほかの組")]
    置き場 = [_行(置き場の頭, 顧客ID=顧客.自社, 会社="作り物A", 組="作り物の組", 物="会社の根", ID=組id),
              _行(置き場の頭, 顧客ID=顧客.他社, 会社="作り物B", 組="ほかの組", 物="会社の根", ID=他id),
              _行(置き場の頭, 顧客ID=顧客.他社, 会社="作り物B", 組="ほかの組", 物="台帳_2099", ID=他id)]
    if 自社の台帳:
        置き場.append(_行(置き場の頭, 顧客ID=顧客.自社, 会社="作り物A", 組="作り物の組", 物="台帳_2099", ID=組id))
    タ = lambda t: 型の口.タブの名("管理表", t)  # noqa: E731
    d.物[設定]["タブ"] = {タ("既定"): [["項目", "今の値", "適用開始"]], タ("会社"): [一覧の頭, *一覧],
                         タ("置き場"): [置き場の頭, *置き場]}
    版を置く(d, 設定)
    社員 = [_行(社員の頭, 顧客ID=顧客.他社, 社員ID="1", 氏名="他社 花子")]
    if 自社の社員:
        社員.append(_行(社員の頭, 顧客ID=顧客.自社, 社員ID="1", 氏名="髙橋 一郎", 勤怠の表記="タカハシ",
                        別名="いっちゃん、イチ,一"))
    本 = d.シートを作る(根id, 型の口.タブの本(マ, "社員"), [型の口.タブの名(マ, "社員")])
    d.物[本]["タブ"] = {型の口.タブの名(マ, "社員"): [社員の頭, *社員]}
    変 = d.シートを作る(根id, 型の口.タブの本(マ, "変更の記録"), [型の口.タブの名(マ, "変更の記録")])
    d.物[変]["タブ"] = {型の口.タブの名(マ, "変更の記録"): [
        変更の頭,
        _行(変更の頭, 顧客ID=顧客.自社, 社員ID="1", 項目="氏名", 前の値="山田 一郎", 新しい値="髙橋 一郎"),
        _行(変更の頭, 顧客ID=顧客.自社, 社員ID="1", 項目="入社日", 前の値="2099-01-01", 新しい値="2099-02-01"),
        _行(変更の頭, 顧客ID=顧客.他社, 社員ID="1", 項目="氏名", 前の値="他社 前子", 新しい値="他社 花子")]}
    if 履歴 is not None:
        h = d.フォルダを作る(組id, 型の口.名("履歴"))
        for n, タブ in 履歴.items():
            s = d.シートを作る(h, n, list(タブ))
            d.物[s]["タブ"] = dict(タブ)
    return d, 根id


def _走る(monkeypatch, capsys, d, argv):
    monkeypatch.setattr(drive口, "開く", lambda **k: d)
    code = 名.main(argv)
    return code, capsys.readouterr()


def test_組の会社の名を社員と変更の記録から読みほかの組の名は出さない(monkeypatch, capsys):
    d, 根id = _事務所()
    code, out = _走る(monkeypatch, capsys, d, ["作り物の組", "--根", 根id])
    assert code == 0, out.err
    行たち = out.out.splitlines()
    assert 行たち[-1] == "#済 1"
    assert set(行たち[:-1]) == {"髙橋 一郎", "高橋 一郎", "タカハシ", "いっちゃん", "イチ", "一", "山田 一郎"}
    assert 行たち[:-1] == sorted(行たち[:-1])
    assert "他社 花子" not in out.out and "2099-01-01" not in out.out


def test_出した表は公開の検査がそのまま読める(monkeypatch, capsys, tmp_path):
    d, 根id = _事務所()
    code, out = _走る(monkeypatch, capsys, d, ["作り物の組", "ほかの組", "--根", 根id])
    assert code == 0, out.err
    # 公開の検査（土台の public-guard の parse_words）と同じ読み: 空でなく # で始まらない行だけが語
    語 = [x.strip() for x in out.out.splitlines() if x.strip() and not x.strip().startswith("#")]
    assert "他社 花子" in 語 and "他社 前子" in 語 and "髙橋 一郎" in 語
    assert out.out.splitlines()[-1] == "#済 2"


def test_9_履歴の前の形のマスタも読む(monkeypatch, capsys):
    前 = {"社員": [["顧客ID", "氏名"], [顧客.自社, "前の形 太郎"]], "変更の記録": [["項目", "前の値", "新しい値"]]}
    d, 根id = _事務所(履歴={"前の形_03_マスタ_20990101": 前, "前の形_ほかの物_20990101": {"社員": [["氏名"], ["読まない 名"]]}})
    code, out = _走る(monkeypatch, capsys, d, ["作り物の組", "--根", 根id])
    assert code == 0, out.err
    assert "前の形 太郎" in out.out and "読まない 名" not in out.out


def test_前の形にタブが無ければ止める(monkeypatch, capsys):
    d, 根id = _事務所(履歴={"前の形_03_マスタ_20990101": {"社員": [["氏名"], ["前の形 太郎"]]}})
    code, out = _走る(monkeypatch, capsys, d, ["作り物の組", "--根", 根id])
    assert code == 1 and out.out == ""
    assert "変更の記録" in out.err and "組 1 つ目" in out.err and "前の形 太郎" not in out.err


def test_回っている会社なのに氏名が0件なら名を出さずに止める(monkeypatch, capsys):
    d, 根id = _事務所(自社の社員=False)
    code, out = _走る(monkeypatch, capsys, d, ["ほかの組", "作り物の組", "--根", 根id])
    assert code == 1 and out.out == ""
    assert "氏名が 0 件" in out.err and "組 2 つ目" in out.err
    assert "作り物の組" not in out.err and 根id not in out.err


def test_立ち上げの会社は氏名が0件でも止めない(monkeypatch, capsys):
    d, 根id = _事務所(自社の状態="立ち上げ", 自社の台帳=False, 自社の社員=False)
    code, out = _走る(monkeypatch, capsys, d, ["作り物の組", "--根", 根id])
    assert code == 0, out.err
    assert out.out.splitlines()[-1] == "#済 1"


def test_管理表に無い組は何も足さず数には入れる(monkeypatch, capsys):
    d, 根id = _事務所()
    code, out = _走る(monkeypatch, capsys, d, ["無い組", "--根", 根id])
    assert code == 0 and out.out == "#済 1\n"


def test_根が無ければ止める(monkeypatch, capsys):
    monkeypatch.delenv(drive口.根の変数名の既定, raising=False)
    code, out = _走る(monkeypatch, capsys, 作り物のDrive(), ["作り物の組"])
    assert code == 1 and out.out == "" and drive口.根の変数名の既定 in out.err


def test_組を渡さなければ使い方の誤り():
    with pytest.raises(SystemExit) as e:
        名.main([])
    assert e.value.code == 64


def test_読めない時は訳にidを出さない(monkeypatch, capsys):
    d, _ = _事務所()
    code, out = _走る(monkeypatch, capsys, d, ["作り物の組", "--根", "1AbCdEfGhIjKlMnOpQrStUvWxYz012345"])
    assert code == 1 and out.out == "" and "1AbCdEfGhIjKlMnOpQrStUvWxYz012345" not in out.err
