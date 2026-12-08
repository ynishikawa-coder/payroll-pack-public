"""複数 の項目の答えの往復（2026-12-08）。作り物の会社 C1 の値だけ。

書き戻しの照らし（初期設定/型の口.py 選べる値の外）を通った値は、読む側がそのまま読む（止めない）。
照らしが書かせない値は、読む側も読まない（黙って一部だけ読まない）。割る字の正本は 型の口.複数の区切り の 1 か所。
- 時間.要確認の時刻: 照らす側＝型の口.選べる値の外・読む側＝初期設定/入口の文脈.py _要確認の時刻
- 割増.固定残業の対象: 照らす側＝型の口.選べる値の外・読む側＝芯/計算/支給控除.py 固定残業の対象を読む（芯の読み手が値の全体を読む）
"""
import importlib.util
import itertools
import sys
from pathlib import Path

import pytest

根 = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(根))
_spec = importlib.util.spec_from_file_location("初期設定_入口の文脈_複数の区切り", 根 / "初期設定" / "入口の文脈.py")
繋 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(繋)
口 = 繋.型の口

from 芯.計算 import 支給控除  # noqa: E402

C = "C1"
名 = "時間.要確認の時刻"


def _読む(値):
    """入口の文脈が会社の決まりから読む組と、止めた事の並び。"""
    止めた, 知らせ = [], []
    組 = 繋._要確認の時刻(C, {"決まり": {(C, "会社"): {名: 値}}}, 知らせ, lambda *a: 止めた.append(a))
    return 組, 止めた


def _組(w):
    欄, _, 出所 = w.partition(":")
    return (欄, 出所)


並び = 口.項目の選択肢(名)
_選び方 = [list(c) for n in (1, 2) for c in itertools.combinations(並び, n)] + [list(並び)]


@pytest.mark.parametrize("選んだ", _選び方, ids=lambda c: "+".join(c))
def test_照らしを通った要確認の時刻は入口がそのまま読む(選んだ):
    値 = 口.複数の区切り.join(選んだ)
    assert 口.選べる値の外(名, 値) == ""
    組, 止めた = _読む(値)
    assert 止めた == []
    assert 組 == {_組(w) for w in 選んだ}


@pytest.mark.parametrize("値", ["退:手書き、出:手書き", "退:手書き,出:手書き", "退勤は手書き", "無し"])
def test_照らしが書かせない要確認の時刻は入口も読まず会社の全員を止める(値):
    assert 口.選べる値の外(名, 値) != ""
    _, 止めた = _読む(値)
    assert [a[0] for a in 止めた] == [名]


def test_止める時の書き方の言葉は正本の区切りの字で書く():
    _, 止めた = _読む("退:手書き、出:手書き")
    assert f"「{口.複数の区切り}」で並べて" in 止めた[0][3]
    assert f"「{口.複数の区切り}」で並べる" in 口.選べる値の外(名, "退:手書き、出:手書き")


def test_空は会社の決まりで足す要確認が無い():
    assert 口.項目(名)["既定"] is None
    assert _読む("") == (set(), [])
    assert _読む(None) == (set(), [])


def test_半角の区切りも同じ字として往復する():
    値 = "退:手書き･出:申請で直した"
    assert 口.選べる値の外(名, 値) == ""
    assert _読む(値) == ({("退", "手書き"), ("出", "申請で直した")}, [])


@pytest.mark.parametrize("値", ["時間外", "法定内残業と時間外", "時間外・深夜", "時間外・深夜・休日", "深夜・休日"])
def test_照らしを通った固定残業の対象は芯の読み手がそのまま読む(値):
    assert 口.選べる値の外("割増.固定残業の対象", 値) == ""
    assert 支給控除.固定残業の対象を読む(値) is not None


@pytest.mark.parametrize("値", ["深夜", "休日", "時間外・時間外", "残業"])
def test_芯の読み手が読まない固定残業の対象は照らしも書かせない(値):
    assert 支給控除.固定残業の対象を読む(値) is None
    assert 口.選べる値の外("割増.固定残業の対象", 値) != ""
