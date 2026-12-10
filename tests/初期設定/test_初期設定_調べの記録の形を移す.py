"""前の形の 11_調べの記録 を型の 13 列へ移す命令の、見出しと手順の守り（行のデータは使わない・見出しだけのタブで照らす）。
書く前に控えのタブを写す・控えが写せなければ何も書かない・既に型の形なら何も書かない・知らない見出しは止まる・--会社 と --書く は一緒に打てない。"""
import importlib.util
import sys
from datetime import datetime
from pathlib import Path

import pytest

根 = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(根))
import drive口  # noqa: E402
from drive口.作り物 import 作り物のDrive  # noqa: E402
from 入口 import 調べの記録 as 入口の記録  # noqa: E402

_spec = importlib.util.spec_from_file_location("形を移す", 根 / "初期設定" / "調べの記録の形を移す.py")
移 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(移)

前の見出し = ["顧客ID", "項目", "社員ID", "値", "方法", "資料", "場所", "原文", "照らした月", "日付", "資料の版", "段", "対象", "効く月"]
今 = datetime(2026, 12, 10, 9, 0, 0)


def _本(見出し):
    d = 作り物のDrive()
    s = d.シートを作る(d.根を作る(), "作り物の記録", [移.タブの名()])
    d.表へ書く(s, drive口.範囲(移.タブの名(), "A1"), [見出し])
    return d, s


def test_前の形の見出しは見るだけでは何も書かない():
    d, s = _本(前の見出し)
    版 = d.版を読む(s)
    code, out = 移.移す(d, s, 今, 書く=False)
    assert code == 0 and out["書いた"] is False and out["既に型の形"] is False
    assert d.版を読む(s) == 版


def test_書くと控えを写してから型の見出しへ移し前の見出しは控えに残る():
    d, s = _本(前の見出し)
    code, out = 移.移す(d, s, 今, 書く=True)
    控え = f"{移.タブの名()}_移す前_20261210_090000"
    assert code == 0 and out["書いた"] is True and out["控えのタブ"] == 控え
    assert d.タブを並べる(s) == [移.タブの名(), 控え]
    assert drive口.同じ行(d.表を読む(s, drive口.範囲(移.タブの名()))[0], 入口の記録.見出し())
    assert drive口.同じ中身(d.表を読む(s, drive口.範囲(控え)), [前の見出し])
    # 2 回目は既に型の形＝何も書かない（控えも増えない）
    code, out = 移.移す(d, s, datetime(2026, 12, 10, 9, 0, 1), 書く=True)
    assert code == 0 and out["書いた"] is False and out["既に型の形"] is True
    assert d.タブを並べる(s) == [移.タブの名(), 控え]


def test_控えが写せなければ何も書かない():
    d, s = _本(前の見出し)
    d.タブを足す(s, [f"{移.タブの名()}_移す前_20261210_090000"])
    版 = d.表を読む(s, drive口.範囲(移.タブの名()))
    code, out = 移.移す(d, s, 今, 書く=True)
    assert code == 2 and out["書いた"] is False and out["赤"]
    assert d.表を読む(s, drive口.範囲(移.タブの名())) == 版


@pytest.mark.parametrize("見出し", [前の見出し + ["知らない列"], 前の見出し + ["社員ID"], ["顧客ID", "", "項目"], []])
def test_読めない見出しは移せないで止まる(見出し):
    d, s = _本(見出し)
    with pytest.raises(移.移せない):
        移.移す(d, s, 今, 書く=True)
    assert d.タブを並べる(s) == [移.タブの名()]


def test_会社と書くは一緒に打てない(capsys):
    assert 移.main(["--書く", "--会社", "作り物", "--根", "作り物"]) == 2
    assert "会社ごとには移せない" in capsys.readouterr().out


_偽のid = "1AbCdEfGhIjKlMnOpQrStUvWxYz0123456789"


@pytest.mark.parametrize("落ちる所", ["タブを写す", "表へまとめて書く"])
def test_例外の文に乗った_id_は返りに出ず控えた後なら控えのタブの名が残る(落ちる所, monkeypatch, capsys):
    """人に見せる返りの赤は main の出す 1 か所で伏せる（写す時・書く時の例外の URL の id も出ない）。"""
    d, s = _本(前の見出し)

    def 落ちる(*a, **k):
        raise RuntimeError(f"<HttpError 403 when requesting https://sheets.googleapis.com/v4/spreadsheets/{_偽のid}:batchUpdate>")

    monkeypatch.setattr(d, 落ちる所, 落ちる)
    monkeypatch.setattr(移.drive口, "開く", lambda **k: d)
    from drive口 import 置き場
    monkeypatch.setattr(置き場, "事務所の物", lambda 口, 根: {移.本の名(): s})
    assert 移.main(["--書く", "--根", "作り物"]) == 2
    出た = capsys.readouterr().out
    assert _偽のid not in 出た and "<id>" in 出た
    if 落ちる所 == "タブを写す":
        assert "控えのタブ" not in 出た and "何も書いていない" in 出た
    else:
        assert 移.控えのタブの名(今)[: len(移.タブの名())] in 出た and '"控えのタブ"' in 出た
