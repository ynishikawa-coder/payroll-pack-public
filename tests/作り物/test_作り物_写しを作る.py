"""見張り: 出口/出す.py --写しを作る が本番の根の外（同じ共有ドライブ）に写しの根を自分で作って本番の木を丸ごと写し、本番へは書かず、
写しから本番を指したまま残さない（作り物の値だけ）。"""
import copy
from datetime import datetime
from zoneinfo import ZoneInfo
import importlib.util
import re
import sys
from pathlib import Path

import pytest

根 = Path(__file__).resolve().parents[2]
if str(根) not in sys.path:
    sys.path.insert(0, str(根))

from drive口.作り物 import 作り物のDrive, シートのmime  # noqa: E402
from 初期設定 import 型の口  # noqa: E402

_s = importlib.util.spec_from_file_location("作り物_写しを作る", 根 / "出口" / "出す.py")
道具 = importlib.util.module_from_spec(_s)
_s.loader.exec_module(道具)


def _本番():
    d = 作り物のDrive()
    ドライブ = d.根を作る("共有", 共有ドライブ=True)
    本番 = d.フォルダを作る(ドライブ, "本番")
    会社たち = d.フォルダを作る(本番, "10_会社")
    組 = d.フォルダを作る(会社たち, "組A")
    決まり = d.シートを作る(組, "1_決まり", ["会社"])
    月 = d.フォルダを作る(組, "2_月ごと")
    メモ = d.ファイルを置く(月, "メモ.txt", "作り物".encode(), "text/plain")
    d._作る(組, "近道", "application/vnd.google-apps.shortcut")
    設定 = d.シートを作る(本番, "3_作り物の本", ["置き場", "既定"])
    d.表へ書く(設定, "'置き場'!A1", [["顧客ID", "会社", "組", "物", "ID"],
                                  ["C1", "会社1", "組A", "決まり", 決まり],
                                  ["C1", "会社1", "組A", "月ごと", 月],
                                  ["C1", "会社1", "組A", "会社の根", 組]])
    d.表へ書く(設定, "'既定'!A1", [["項目", "今の値"], ["リンク", f"https://作り物.invalid/{メモ}?x=1"],
                                 ["根", 本番], ["数", "12"]])
    所 = 型の口.Driveの版の所()
    管理 = d.シートを作る(本番, 型の口.Driveの名(所["シート"]), [既定のタブ()])
    d.表へ書く(管理, f"'{既定のタブ()}'!A1", [["項目", "今の値", "適用開始"], [所["項目"], "v0.0.1", ""]])
    return d, 本番, ドライブ, {"決まり": 決まり, "月": 月, "メモ": メモ, "設定": 設定, "管理": 管理}


_時 = datetime(2026, 12, 8, 9, 30, 5, tzinfo=ZoneInfo("Asia/Tokyo"))


def 既定のタブ():
    所 = 型の口.Driveの版の所()
    return 型の口.タブの名(所["シート"], 所["タブ"])


def _木(d, 根id):
    out, 待ち = {}, [(根id, "")]
    while 待ち:
        i, 道 = 待ち.pop()
        for x in d.子を並べる(i):
            out[道 + "/" + x["name"]] = x
            if x["mimeType"] == "application/vnd.google-apps.folder":
                待ち.append((x["id"], 道 + "/" + x["name"]))
    return out


def test_本番の木を丸ごと写し本番は変えない():
    d, 本番, ドライブ, ids = _本番()
    前 = copy.deepcopy(d.物)
    外, 数 = 道具.写す(d, 本番, 今=_時)
    本番のid = set(前)
    assert d.親を読む(外) == {"親": ドライブ, "ドライブ": ドライブ}   # 本番の根の隣（同じ共有ドライブ・本番の木の外）
    assert d.物[外]["name"] == "給与の写し_2026-12-08_093005"
    assert {i: d.物[i] for i in 本番のid} == 前   # 本番の物は 1 つも変わらない（版も）
    本番の木, 写しの木 = _木(d, 本番), _木(d, 外)
    assert set(写しの木) == set(本番の木) - {"/10_会社/組A/近道"}
    assert all(x["id"] not in 本番のid for x in 写しの木.values())
    assert 数 == {"フォルダ": 3, "ファイル": 4, "写さなかったショートカット": 1, "書き換えたシート": 1, "書き換えたセル": 5}
    assert d.ファイルを読む(写しの木["/10_会社/組A/2_月ごと/メモ.txt"]["id"]) == "作り物".encode()


def test_写しのシートは本番を指さず写しを指す():
    d, 本番, _, ids = _本番()
    外, _ = 道具.写す(d, 本番)
    写し = _木(d, 外)
    設定 = 写し["/3_作り物の本"]["id"]
    置き場 = d.表を読む(設定, "'置き場'!A1:ZZ")
    assert [r[4] for r in 置き場[1:]] == [写し["/10_会社/組A/1_決まり"]["id"], 写し["/10_会社/組A/2_月ごと"]["id"],
                                         写し["/10_会社/組A"]["id"]]
    既定 = d.表を読む(設定, "'既定'!A1:ZZ")
    assert 既定[1][1] == f"https://作り物.invalid/{写し['/10_会社/組A/2_月ごと/メモ.txt']['id']}?x=1"
    assert 既定[2][1] == 外 and 既定[3][1] == "12"
    本番のid = {i for i, x in d.物.items() if i == 本番 or x["id"] in _本番のid(d, 本番)}
    for x in 写し.values():
        if x["mimeType"] == シートのmime:
            for t in d.タブを並べる(x["id"]):
                for 行 in d.表を読む(x["id"], f"'{t}'!A1:ZZ"):
                    assert not {i for 字 in 行 for i in re.findall(r"作り物-\d+", 字)} & 本番のid


def _本番のid(d, 本番):
    return {x["id"] for x in _木(d, 本番).values()} | {本番}


@pytest.mark.parametrize("どこ", ["マイドライブ", "共有ドライブの頭", "同じ名が在る"])
def test_写しの根を本番の外の同じ共有ドライブに置けなければ何も作らずに止める(どこ):
    """本番の根がマイドライブ（写しが鍵の持ち主にしか見えない）・共有ドライブの頭（木の外が無い）・同じ名の写しの根が既に在る
    時は、写しの根を作らずに止める（呼ぶ側にフォルダを作らせない）。"""
    d, 本番, ドライブ, ids = _本番()
    if どこ == "マイドライブ":
        d.物[ドライブ].pop("共有ドライブ")
    elif どこ == "共有ドライブの頭":
        d.物[本番].update({"親": None, "共有ドライブ": True})
    else:
        d.フォルダを作る(ドライブ, 道具.写しの根の名(_時))
    前 = copy.deepcopy(d.物)
    with pytest.raises(道具.写せない):
        道具.写す(d, 本番, 今=_時)
    assert d.物 == 前


@pytest.mark.parametrize("版", ["v999.0.0", "", "読めない"])
def test_本番の版がパックより新しいか空か読めなければ何も作らずに止める(版):
    """写しの元（本番）の版も照らす（drive口/置き場.py の 写しの元の物）: パックの版と同じか前の版の印だけを写す。
    新しい・空・読めない版の Drive は、木をたどる前に 版が違う で止め、写しの根にも本番にも何も作らない。"""
    from drive口 import 置き場 as 置き場の口
    d, 本番, _, ids = _本番()
    if 版 == "読めない":
        d.物[ids["管理"]]["タブ"] = {}
    else:
        d.表へ書く(ids["管理"], f"'{既定のタブ()}'!B2", [[版]])
    前 = copy.deepcopy(d.物)
    with pytest.raises(置き場の口.版が違う):
        道具.写す(d, 本番)
    assert d.物 == 前


def test_命令は写しの根を受け取らず_古い引数は鍵を開く前に拒む(monkeypatch, capsys):
    """写しの根は命令が作る（呼ぶ側が id を渡す形は畳んだ）。古い --写しの根 は使い方の誤り（64）で、鍵を開かない。"""
    monkeypatch.setenv("PAYROLL_OFFICE_ROOT_ID", "作り物-本番")
    monkeypatch.setattr(道具.drive口, "開く", lambda **k: pytest.fail("鍵を開いた"))
    with pytest.raises(SystemExit) as e:
        道具.main(["--写しを作る", "--写しの根", "作り物-外"])
    assert e.value.code == 64
    assert "作り物-本番" not in capsys.readouterr().err


def test_写しの管理表に写しの印を書き_本番には書かない():
    """写しの印は写しの管理表「既定」にだけ書く（本番の管理表は変えない）。2 度書いても 1 行。印の無い写しは作業中のパックで回らない。"""
    d, 本番, _, ids = _本番()
    前 = copy.deepcopy(d.物[ids["管理"]])
    外, _ = 道具.写す(d, 本番)
    assert d.物[ids["管理"]] == 前
    所 = 型の口.Driveの版の所()
    写しの管理 = _木(d, 外)["/" + 型の口.Driveの名(所["シート"])]["id"]
    格子 = d.表を読む(写しの管理, f"'{既定のタブ()}'!A1:ZZ")
    assert [r[:2] for r in 格子[1:]] == [[所["項目"], "v0.0.1"], [所["写しの項目"], 道具.写しの印の値()]]
    道具.写しの印を書く(d, 外)
    assert d.表を読む(写しの管理, f"'{既定のタブ()}'!A1:ZZ") == 格子
    from drive口 import 置き場 as 置き場の口
    assert 置き場の口.Driveの版と写しを読む(d, {型の口.Driveの名(所["シート"]): 写しの管理}) == ("v0.0.1", 道具.写しの印の値())
    assert 置き場の口.Driveの版と写しを読む(d, {型の口.Driveの名(所["シート"]): ids["管理"]}) == ("v0.0.1", "")


def test_前の形の管理表の写しは前の名のタブに写しの印を書く():
    """新しい「既定」のタブが無く前の名のタブ（道具/移し/ の部品が知る）だけの Drive の写しは、前の名のタブに印を書く
    （移しを当てる.py --Driveの版を書く がそのタブを丸ごと新しいタブへ移す時に印も移る）。本番は変えない。"""
    s = importlib.util.spec_from_file_location("作り物_写し_前の形", 根 / "道具" / "移し" / "_新しい形.py")
    形 = importlib.util.module_from_spec(s)
    s.loader.exec_module(形)
    d, 本番, _, ids = _本番()
    t = d.物[ids["管理"]]["タブ"]
    t[形.前の形の既定のタブ] = t.pop(既定のタブ())
    前 = copy.deepcopy(d.物[ids["管理"]])
    外, _ = 道具.写す(d, 本番)
    assert d.物[ids["管理"]] == 前
    所 = 型の口.Driveの版の所()
    写しの管理 = _木(d, 外)["/" + 型の口.Driveの名(所["シート"])]["id"]
    assert 既定のタブ() not in d.タブを並べる(写しの管理)   # 新しいタブは作らない（移すのは --Driveの版を書く）
    格子 = d.表を読む(写しの管理, f"'{形.前の形の既定のタブ}'!A1:ZZ")
    assert [r[:2] for r in 格子[1:]] == [[所["項目"], "v0.0.1"], [所["写しの項目"], 道具.写しの印の値()]]


def test_管理表の無い木は版も写しの印も無く何も作らずに止める():
    """管理表が無い本番は版が読めない＝木をたどる前に 版が違う で止める（写しの印の無い写しを作らない）。"""
    from drive口 import 置き場 as 置き場の口
    d, 本番, _, ids = _本番()
    d.物.pop(ids["管理"])
    d.版の履歴.pop(ids["管理"], None)
    前 = copy.deepcopy(d.物)
    with pytest.raises(置き場の口.版が違う, match="管理表"):
        道具.写す(d, 本番)
    assert d.物 == 前


def test_書いた記録は写しの根の9_履歴へだけ置き_本番へは書かない():
    """台帳 K21: 写しを作る の書き込みも全部記録に残し、置き場は写しの根（本番の 9_履歴 へは書かない）。止めた時は置き場を決めない。"""
    import drive口
    d, 本番, ドライブ, ids = _本番()
    前 = copy.deepcopy(d.物)
    口 = drive口.記録する口(d, "出口/出す.py --写しを作る")
    外, _ = 道具.写す(口, 本番, 今=_時)
    assert {i: d.物[i] for i in 前} == 前 and 口.待ちの数() == 0
    写し = _木(d, 外)
    本 = [x for 道, x in 写し.items() if 道.startswith("/9_履歴/" + drive口.書いた記録の頭)]
    assert len(本) == 1
    行たち = d.表を読む(本[0]["id"], drive口.範囲(drive口.書いた記録のタブ))
    assert 行たち[0] == list(drive口.書いた記録の見出し)
    assert {r[5] for r in 行たち[1:]} >= {"フォルダを作る", "ファイルを複製する", "表へまとめて書く"}
    口2 = drive口.記録する口(d, "出口/出す.py --写しを作る")
    d.物[ドライブ].pop("共有ドライブ")   # マイドライブの本番＝写しの根を置けず止める
    with pytest.raises(道具.写せない):
        道具.写す(口2, 本番)
    assert 口2.記録の根() is None


def test_写す途中で止まった元の止まりを記録の書き出しが隠さない(monkeypatch):
    import drive口
    d, 本番, _, ids = _本番()
    口 = drive口.記録する口(d, "出口/出す.py --写しを作る")
    monkeypatch.setattr(道具, "写しの印を書く", lambda *a: (_ for _ in ()).throw(RuntimeError("作り物の止まり")))
    monkeypatch.setattr(口, "書き出す", lambda: (_ for _ in ()).throw(drive口.書いた記録を残せない("作り物")))
    with pytest.raises(RuntimeError, match="作り物の止まり"):
        道具.写す(口, 本番)


def test_写しのシートの書き換えは本ごとに1度のまとめた書きで_確かめと読み返しも1度ずつ():
    d, 本番, _, _ = _本番()
    d.呼びを数え直す()
    _, 数 = 道具.写す(d, 本番)
    呼び = d.呼びの数()
    # 書き換えたシート（5 セル）と 写しの管理表の印 の 2 つの本 → まとめた書きは本ごとに 1 度
    assert 数["書き換えたシート"] == 1 and 数["書き換えたセル"] == 5
    assert 呼び.get("表へまとめて書く") == 2 and 呼び.get("表へまとめて書く の塊") == 2 and not 呼び.get("表へ書く") and not 呼び.get("表へ足す")
