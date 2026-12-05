"""回帰の見張り（台帳 K21）: Drive へ書く口を通る全部の書き込みが、事務所の根/9_履歴/書いた記録_<YYYY-MM> に 1 行を残し、
書く口を通らない書き込みが無い。点検（道具/書いた記録の点検.py）は Drive の版の履歴と突き合わせ、記録の無い書き込みを出す。
値は全部作り物（id は作り物の口が振る字だけ）。

- 包むのは drive口.開く の 1 か所・包みは書く面の全部（と隠れた消し）を記録し、読む面は記録しない
- 実の口・作り物の口の公の口は約束（読む面 ∪ 書く面）の外に無い＝約束の外の書く口（記録を通らない書き込み）が無い
- 実の口（_google）を作るのは drive口.開く だけ
- 置き場（事務所の根）が決まるまで行は待ち、事務所の物（版の照らし）が決める。決まらないまま書き出すと止める
- 命令を通しで回すと、その命令が Drive に残した版の全部に記録が当たる（点検で記録の無い書き込みが 0）・人の手の書き込みは出る
"""
import importlib.util
import inspect
import json
import re
from datetime import datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

import pytest

import drive口
from drive口 import _google, 作り物, 置き場 as 置き場の口
from drive口.作り物 import 作り物のDrive
from 初期設定 import 型の口
from 作り物のDriveの版 import 版を置く

根 = Path(__file__).resolve().parents[2]
日本 = ZoneInfo("Asia/Tokyo")
今 = datetime(2099, 3, 10, 9, 30, 0, tzinfo=日本)


def _読み込む(名, 道):
    s = importlib.util.spec_from_file_location(名, 根 / 道)
    m = importlib.util.module_from_spec(s)
    s.loader.exec_module(m)
    return m


当 = _読み込む("移しを当てる_書いた記録", "道具/移しを当てる.py")
点 = _読み込む("書いた記録の点検", "道具/書いた記録の点検.py")
消 = _読み込む("古いタブを消す_書いた記録", "道具/古いタブを消す.py")


class _時計:
    def __init__(self, t=今):
        self.t = t

    def __call__(self):
        self.t += timedelta(seconds=1)
        return self.t


def _事務所():
    d = 作り物のDrive()
    時 = _時計()
    d.時計 = 時
    r = d.根を作る("給与計算")
    管 = d.シートを作る(r, 型の口.Driveの名("管理表"), [型の口.タブの名("管理表", t) for t in ("置き場", "会社")])
    d.物[管]["タブ"][型の口.タブの名("管理表", "置き場")] = [型の口.見出し("管理表", "置き場")]
    d.物[管]["タブ"][型の口.タブの名("管理表", "会社")] = [型の口.見出し("管理表", "会社")]
    版を置く(d, 管)
    return d, r, 管, 時


def _記録(d, r, 月="2099-03"):
    return 点.記録を読む(d, r, 月)


def test_書く面の全部を記録し_読む面は記録しない():
    d, r, 管, 時 = _事務所()
    口 = drive口.記録する口(d, "作り物の命令 --当てる", 時計=時)
    置き場の口.事務所の物(口, r)   # 置き場が決まる
    f = 口.フォルダを作る(r, "作り物のフォルダ")
    s = 口.シートを作る(f, "作り物の本", ["一"])
    口.作ったシートにタブを持たせる(s, ["一", "二"])
    口.タブを足す(s, ["三"])
    口.タブの名を変える(s, [("三", "四")])
    口.タブの並びを変える(s, ["四", "一", "二"])
    口.格子を広げる(s, "一", 10, 5)
    口.表へ書く(s, drive口.範囲("一", "A1"), [["作り物の値"]])
    口.表へ足す(s, drive口.範囲("一"), [["足した値"], ["消す値"]])
    口.式を書く(s, "二", "=1+1")
    口.セルを書く(s, "一", 1, 0, [[{"種": "数", "値": 12, "形": {"type": "NUMBER", "pattern": "#,##0"}}]])
    口.タブを守る(s, "二", "作り物の守り")
    x = 口.ファイルを置く(f, "作り物.txt", b"a", "text/plain")
    口.ファイルを書き換える(x, b"b")
    y = 口.ファイルを複製する(x, f, "作り物の写し.txt")
    口.名を変える(y, "作り物の写し2.txt")
    口.移す(y, r)
    口.印を書く(y, "fake_key", "作り物の印")
    with pytest.raises(drive口.消せない):
        口.行を消す(s, "一", 3, ["消す値"])   # 既定の口は消さない＝記録しない
    当.消しを開けた口(口).行を消す(s, "一", 3, ["消す値"])   # 開けた消しは包みを通って記録する
    口.表へまとめて書く(s, [(drive口.範囲("一", "C1"), [["まとめた値"]])])
    口.表へ足す(s, drive口.範囲("一"), [["まとめて消す値"]])
    with pytest.raises(drive口.消せない):
        口.行をまとめて消す(s, "一", [(3, ["まとめて消す値"])])   # まとめ消しも既定の口は消さない
    当.消しを開けた口(口).行をまとめて消す(s, "一", [(3, ["まとめて消す値"])])
    消.消しを開けた口(口).タブを消す(s, "四", 口.表を読む(s, drive口.範囲("四")))
    for n in drive口.読む面:   # 読むのは記録しない
        assert n not in 記録する口の書く名()
    口.子を並べる(r), 口.表を読む(s, drive口.範囲("一")), 口.版を読む(s)
    口.書き出す()
    行たち = _記録(d, r)
    操作 = [x["操作"] for x in 行たち]
    assert sorted(set(操作)) == sorted(drive口.書く面)
    assert 操作.count("行を消す") == 1 and 操作.count("タブを消す") == 1
    for x in 行たち:
        assert x["命令"] == "作り物の命令 --当てる" and x["パックの版"] == 型の口.版() and x["file"]
        assert set(x) == set(drive口.書いた記録の見出し)
    assert [x for x in 行たち if x["操作"] == "表へ書く"][0]["file"] == s
    assert [x for x in 行たち if x["操作"] == "ファイルを複製する"][0]["file"] == y   # 作る物は作った id
    assert "作り物の値" not in json.dumps(行たち, ensure_ascii=False)   # 値は書かない
    assert "#,##0" not in json.dumps(行たち, ensure_ascii=False)   # セルを書く の値（型と形）も書かない


def 記録する口の書く名():
    return {n for n, v in vars(drive口.記録する口).items() if inspect.isfunction(v) and getattr(v, "__name__", "") == n
            and n in set(drive口.書く面) | {"_行を消す", "_タブを消す"}}


def test_包みは書く面の全部と隠れた消しを持つ():
    assert 記録する口の書く名() == set(drive口.書く面) | {"_行を消す", "_タブを消す"}


@pytest.mark.parametrize("口の型, 手伝い", [(_google.Googleの口, set()), (作り物.作り物のDrive, {"根を作る", "格子を決める", "呼びの数", "呼びを数え直す"})])
def test_口の公の口は約束の外に無い(口の型, 手伝い):
    """約束（読む面 ∪ 書く面）の外の公の口は、包み（記録する口）を通らない書き込みになりうる＝無い事を見る（作り物は試験の手伝いだけ）。"""
    公 = {n for n, v in vars(口の型).items() if inspect.isfunction(v) and not n.startswith("_")}
    assert 公 - set(drive口.読む面) - set(drive口.書く面) == 手伝い
    assert set(drive口.読む面) | set(drive口.書く面) <= 公


def test_実の口を作るのは開くだけで_開くは記録する口を返す(monkeypatch):
    出る = sorted(str(p.relative_to(根)) for p in 根.rglob("*.py")
                if {"tests", ".git"}.isdisjoint(p.relative_to(根).parts)
                and re.search(r"_google\.開く\(|Googleの口\(", p.read_text(encoding="utf-8")))
    assert 出る == ["drive口/__init__.py", "drive口/_google.py"]
    d = 作り物のDrive()
    monkeypatch.setattr(_google, "開く", lambda **k: d)
    口 = drive口.開く(命令="作り物の命令")
    assert isinstance(口, drive口.記録する口) and 口.命令 == "作り物の命令"


def test_置き場が決まるまで待ち_決まらずに書き出すと止める():
    d, r, 管, 時 = _事務所()
    口 = drive口.記録する口(d, "作り物の命令", 時計=時)
    口.フォルダを作る(r, "先に書いた")
    assert 口.待ちの数() == 1
    with pytest.raises(drive口.書いた記録を残せない):
        口.書き出す()
    置き場の口.事務所の物(口, r)   # 版の照らしの 1 か所が置き場を決め、待ちを書き出す
    assert 口.待ちの数() == 0 and [x["操作"] for x in _記録(d, r)] == ["フォルダを作る"]
    名 = [x["name"] for x in d.子を並べる(d.名で引く(r, 型の口.名("履歴"))["id"])]
    assert 名 == [drive口.書いた記録の名(今)]
    assert 名[0] == "書いた記録_2099-03"


def test_読む口や消せる口で包んでも置き場を決められる():
    d, r, 管, 時 = _事務所()
    口 = drive口.記録する口(d, "作り物の命令", 時計=時)
    点検 = _読み込む("移しの点検_書いた記録", "道具/移しの点検.py")
    置き場の口.事務所の物(点検.読む口(当.消しを開けた口(口)), r)
    assert 口.記録の根() == r


def test_命令を通しで回すと残した版の全部に記録が当たり_人の手は出る(capsys):
    """移しを当てる --Driveの版を書く を包んだ口で回す: 控え・版の行・移しの記録の全部が記録を持つ＝点検で記録の無い書き込みが 0。
    その後に人の手で管理表を書くと、点検が記録の無い書き込みとして出す。"""
    d, r, 管, 時 = _事務所()
    # 版更新は質問と回答も点検する。一覧の式は統合入口に作らせ、その書き込みも記録で照らす。
    型 = 型の口.シートの型("質問と回答")
    問 = d.シートを作る(r, 型の口.Driveの名("質問と回答"))
    d.物[問]["タブ"] = {
        t["名"]: [型の口.Driveの見出し(型["シート"], t["タブ"])]
        for t in 型["タブ"] if t.get("形") != "見る"}
    一覧 = next(t for t in 型["タブ"] if t.get("形") == "見る")
    # 式は統合入口が書く。作り物は計算しないため、空の問いに対する表示値を明示する。
    d.物[問]["計算結果"] = {一覧["名"]: [list(一覧["見せる列"])]}
    # 必須のマスタは空の本だけ用意し、見出しの補完も実際の移行と書いた記録を通す。
    本たち = {}
    型 = 型の口.シートの型("マスタ")
    for t in 型["タブ"]:
        本 = 型の口.タブの本(型["シート"], t["タブ"])
        if 本 not in 本たち:
            本たち[本] = d.シートを作る(r, 本)
        d.物[本たち[本]]["タブ"][t["名"]] = []
    d.物[管]["タブ"][型の口.タブの名("管理表", "既定")][1][1] = "v0.0.1"   # 版の行を古くして書く物を作る
    口 = drive口.記録する口(d, "道具/移しを当てる.py --Driveの版を書く --当てる", 時計=時)
    assert 当.main(["--根", r, "--Driveの版を書く", "--当てる"], 口=口, 今=今) == 0
    口.書き出す()
    capsys.readouterr()
    assert 点.main(["--根", r, "--月", "2099-03"], 口=d) == 0
    out = json.loads(capsys.readouterr().out)
    assert out["記録の無い書き込み"] == [] and out["記録の行"] >= 3 and out["版"] >= 1
    d.誰 = "作り物の人"   # Sheets の画面で人が書いた
    時.t += timedelta(hours=3)
    d.表へ書く(管, drive口.範囲(型の口.タブの名("管理表", "既定"), "C2"), [["人の字"]])
    assert 点.main(["--根", r, "--月", "2099-03"], 口=d) == 1
    out = json.loads(capsys.readouterr().out)
    assert [(x["誰"], x["物"]) for x in out["記録の無い書き込み"]] == [("作り物の人", 型の口.Driveの名("管理表"))]
    assert r not in json.dumps(out, ensure_ascii=False) and 管 not in json.dumps(out, ensure_ascii=False)


def test_点検は版の違うDriveでは止める(capsys):
    d, r, 管, 時 = _事務所()
    版を置く(d, 管, "v0.0.1")
    assert 点.main(["--根", r, "--月", "2099-03"], 口=d) == 2
    assert "版が違う" in capsys.readouterr().err


def test_命令の名は引数の名だけで値を持たない():
    assert drive口.今の命令([str(根 / "道具" / "移しを当てる.py"), "--根", "作り物-1", "--当てる", "--印=abc"]) \
        == "道具/移しを当てる.py --根 --当てる --印"


def _本番にする(d, 管):
    所 = 型の口.Driveの版の所()
    既定 = d.物[管]["タブ"][型の口.タブの名(所["シート"], 所["タブ"])]
    既定[:] = [x for x in 既定 if not (x and x[0] == 所["写しの項目"])]


def test_版の門で止めた本番には書いた記録を置かない(monkeypatch):
    """見直しの赤: 置き場を版の照らしの前に決めると、作業中のパックで本番を開いて止まる前に本番の 9_履歴 へ記録の本を作った。"""
    monkeypatch.setattr(型の口, "形の版", lambda: "v0.9+未リリース")
    d, r, 管, 時 = _事務所()
    版を置く(d, 管, "v0.9+未リリース")
    _本番にする(d, 管)
    口 = drive口.記録する口(d, "作り物の命令", 時計=時)
    口._待ち.append((今, ["作り物の待ち"]))   # 前に書いた物の待ちが在っても、止めた根へは出さない
    with pytest.raises(置き場の口.版が違う):
        置き場の口.事務所の物(口, r)
    assert 当.main(["--根", r, "--Driveの版を書く", "--当てる"], 口=口, 今=今) == 2
    assert 口.記録の根() is None
    assert sorted(x["name"] for x in d.子を並べる(r)) == [型の口.Driveの名("管理表")]


def test_同じ根を決め直しても書き出さず_まとめる数ごとに書く():
    d, r, 管, 時 = _事務所()
    口 = drive口.記録する口(d, "作り物の命令", 時計=時)
    置き場の口.事務所の物(口, r)
    口.フォルダを作る(r, "作り物の一")
    置き場の口.事務所の物(口, r)   # 同じ根: 待ちは出さない
    drive口.記録の根を決める(口, r)
    assert 口.待ちの数() == 1


def test_範囲に_Drive_の_id_を入れない():
    d, r, 管, 時 = _事務所()
    口 = drive口.記録する口(d, "作り物の命令", 時計=時)
    置き場の口.事務所の物(口, r)
    f = 口.フォルダを作る(r, "作り物のフォルダ")
    x = 口.ファイルを置く(f, "作り物.txt", b"a", "text/plain")
    y = 口.ファイルを複製する(x, f, "作り物の写し.txt")
    口.移す(y, r)
    口.書き出す()
    for 行 in _記録(d, r):
        assert not re.search(r"作り物-\d+", 行["範囲"]), 行
    assert [x_["file"] for x_ in _記録(d, r) if x_["操作"] == "移す"] == [y]


def test_点検は月の境の前後の記録で照らす(capsys):
    """3 月末に書いた記録と、4 月頭に付いた版（数秒のずれ）を、4 月の点検が記録の無い書き込みにしない。"""
    d, r, 管, _ = _事務所()
    境 = datetime(2099, 3, 31, 23, 59, 58, tzinfo=日本)
    時 = _時計(境)
    d.時計 = lambda: 境 + timedelta(seconds=7)   # Drive の版は月を越えた時刻に付いた
    口 = drive口.記録する口(d, "作り物の命令", 時計=時)
    置き場の口.事務所の物(口, r)
    口.表へ書く(管, drive口.範囲(型の口.タブの名("管理表", "既定"), "C2"), [["作り物"]])
    口.書き出す()
    assert 点.main(["--根", r, "--月", "2099-04"], 口=d) == 0
    out = json.loads(capsys.readouterr().out)
    assert out["記録の無い書き込み"] == [] and out["記録の行"] == 0 and out["版"] >= 1
