"""Drive の口の タブを写す（同じシートの中でタブを丸ごと写す）の守り。
形を移す命令が、書く前に元のタブを同じシートの中へ控えとして写す時の道。元は変えない・元が無ければ・新しい名が在れば
何も打たずに止まる。作り物のDrive と、作り物の頼みで組んだ Googleの口 で照らす（本物の Google には触らない）。"""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import drive口  # noqa: E402
from drive口 import _google  # noqa: E402
from drive口.作り物 import 作り物のDrive  # noqa: E402


def _三枚のシート():
    d = 作り物のDrive()
    s = d.シートを作る(d.根を作る(), "作り物の記録", ["表紙", "元", "後ろ"])
    d.表へ書く(s, drive口.範囲("元", "A1"), [["見出し1", "見出し2"], ["a", "=1+1"]])
    d.格子を広げる(s, "元", 1500, 40)
    return d, s


def test_作り物_タブを写すと元のすぐ後ろへ中身と格子ごと写り元は変わらない():
    d, s = _三枚のシート()
    元の版 = d.版を読む(s)
    d.タブを写す(s, "元", "元の控え")
    assert d.タブを並べる(s) == ["表紙", "元", "元の控え", "後ろ"]
    assert d.表を読む(s, drive口.範囲("元の控え")) == d.表を読む(s, drive口.範囲("元")) == [["見出し1", "見出し2"], ["a", "=1+1"]]
    assert d.格子を読む(s)["元の控え"] == d.格子を読む(s)["元"]
    assert d.版を読む(s) != 元の版
    # 写しは元と分かれている（写しへ書いても元は変わらない）
    d.表へ書く(s, drive口.範囲("元の控え", "A2"), [["z"]])
    assert d.表を読む(s, drive口.範囲("元")) == [["見出し1", "見出し2"], ["a", "=1+1"]]


def test_作り物_元が無い_新しい名が在るなら何も変えない():
    d, s = _三枚のシート()
    元の版 = d.版を読む(s)
    with pytest.raises(drive口.見つからない):
        d.タブを写す(s, "無いタブ", "控え")
    with pytest.raises(ValueError):
        d.タブを写す(s, "元", "後ろ")
    assert d.タブを並べる(s) == ["表紙", "元", "後ろ"]
    assert d.版を読む(s) == 元の版


class _頼み:
    def __init__(self, 帳, 返す):
        self.帳, self._返す = 帳, 返す
        self.uri = "https://sheets.googleapis.com/v4/spreadsheets/作り物のシート/x"
        self.method = "POST"

    def execute(self):
        return self._返す()


class _作り物のSheets:
    def __init__(self, タブ):
        self.タブ = list(タブ)
        self.体: list[dict] = []

    def spreadsheets(self):
        return self

    def get(self, *, spreadsheetId, fields, **kw):
        return _頼み(self.体, lambda: {"sheets": [{"properties": {"sheetId": i + 7, "title": t}} for i, t in enumerate(self.タブ)]})

    def batchUpdate(self, *, spreadsheetId, body):
        return _頼み(self.体, lambda: self.体.append(body) or {})


def _Googleの口(s):
    return _google.Googleの口(None, s, 枠=_google._読み書きの枠(50, 時計=lambda: 0.0, 眠る=lambda x: None))


def test_Googleの口_タブを写すは元のidから1つのduplicateSheetを元のすぐ後ろへ打つ():
    s = _作り物のSheets(["表紙", "元", "後ろ"])
    _Googleの口(s).タブを写す("作り物のシート", "元", "元の控え")
    assert s.体 == [{"requests": [{"duplicateSheet": {"sourceSheetId": 8, "insertSheetIndex": 2, "newSheetName": "元の控え"}}]}]


def test_Googleの口_元が無い_新しい名が在るなら打たない():
    s = _作り物のSheets(["表紙", "元", "後ろ"])
    with pytest.raises(drive口.見つからない):
        _Googleの口(s).タブを写す("作り物のシート", "無いタブ", "控え")
    with pytest.raises(ValueError):
        _Googleの口(s).タブを写す("作り物のシート", "元", "後ろ")
    assert s.体 == []


def test_タブを写すは書く面にある():
    assert "タブを写す" in drive口.書く面 and "タブを写す" not in drive口.読む面
