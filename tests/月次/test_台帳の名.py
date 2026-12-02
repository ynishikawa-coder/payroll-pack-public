"""月次/台帳の名.py: 物の名（鍵）を型のタブの名へ結ぶ。古いタブの名は新しいタブへ読み替えない。"""
import importlib.util
import sys
from pathlib import Path

import pytest

_根 = Path(__file__).resolve().parents[2]
if str(_根) not in sys.path:
    sys.path.insert(0, str(_根))


def _読む(名, 道):
    spec = importlib.util.spec_from_file_location(名, _根 / 道)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


名 = _読む("試験_台帳の名", "月次/台帳の名.py")

番号つき = ["1_読んだままの勤怠", "2_読んだままの勤怠の区間", "3_確定した勤怠", "4_確定した勤怠の区間",
          "5_その月だけの指示", "6_締まった勤怠", "7_賞与の支給一覧"]


@pytest.mark.parametrize("鍵, 先", [
    ("読んだままの勤怠", "1_読んだままの勤怠"), ("確定した勤怠の区間", "4_確定した勤怠の区間"),
    ("その月だけの指示", "5_その月だけの指示"), ("賞与の支給一覧", "7_賞与の支給一覧"),
    ("締まった勤怠", "6_締まった勤怠"),
])
def test_番号つきの名へ結ぶ(鍵, 先):
    assert 名.タブの名("台帳", 鍵, 番号つき) == 先


def test_同じ名のタブが在ればそれ():
    assert 名.タブの名("台帳", "締まった勤怠", ["締まった勤怠", "6_締まった勤怠"]) == "締まった勤怠"


@pytest.mark.parametrize("古い名", ["締めの記録", "人ごとの月の数字"])
def test_古いタブの名は新しいタブへ読み替えない(古い名):
    assert 名.タブの名("台帳", 古い名, 番号つき) == 古い名


def test_結べない名は鍵のまま返す():
    assert 名.タブの名("台帳", "知らないタブ", 番号つき) == "知らないタブ"
