"""足りない値を埋めずに止め、足りない物を返す（設計 §11.8・作り物の値だけ）。

前: 空の決まり・人の値は 見当（下限・既定の値）で仮に計算し、額を持ったまま仮の印を付けた。
後: 芯/計算 は足りない値を 0・下限・法の値・見当で埋めない。その人の帳の額を全部 None にし、
    計算で足りない物 = [{項目, 日, 訳}] を返す（額を出さない＝出口へ渡る額が無い）。
- 全部を答えた人は足りない物が空で額が出る（この試験の土台が効いている）
- 人の値（社保.標準報酬）が空: 足りない物にその名が載り、総支給額・差引支給額を含む全部の額が None
- 会社の決まり（日割.割る数）が空で月の途中の入社: 日割する人だけ止まる
- 誤りを戻すと赤: 空を見当や 0 で埋める道へ戻すと額が出る（None でなくなる）
"""
import sys
import tempfile
from pathlib import Path

import pytest

for p in (Path(__file__).resolve().parent,):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))

from 作る_計算 import 月の数字, 決まり, 人, 置き場  # noqa: E402
from 芯.計算 import 要る値  # noqa: E402
from 芯.形 import 数  # noqa: E402
from 芯.計算.支給控除 import 一人  # noqa: E402
from tests.conftest import 一人の固定月給の判定  # noqa: E402

pytestmark = pytest.mark.既定の答え無し


def _計算(決=None, 人の値=None):
    v = {**(決 if 決 is not None else 決まり()), **(人の値 or 人())}
    固定 = 一人の固定月給の判定(v)
    値たち, 事前 = 要る値.確かめる(v, None, 固定)
    x = 一人("2027-02", 値たち, {r["項目"]: (数(r["値"]), "確定", "") for r in 月の数字()}, {},
            置き場(Path(tempfile.mkdtemp())), 事前, 固定月給=固定)
    return x, x.計算()


def _止まった(x, 帳, 名):
    足りない = x.計算で足りない物
    assert 足りない and all(set(r) == {"項目", "日", "訳"} for r in 足りない), 足りない
    assert all(r["日"] is None or len(r["日"]) == 10 for r in 足りない), 足りない   # 日は YYYY-MM-DD か None
    assert 名 in {r["項目"] for r in 足りない}, 足りない
    assert 帳.項目["総支給額"].値 is None and 帳.項目["差引支給額"].値 is None
    assert all(y.値 is None for y in 帳.項目.values())   # 埋めた額を 1 つも出さない


def test_全部を答えた人は足りない物が無く額が出る():
    x, 帳 = _計算()
    assert x.計算で足りない物 == []
    assert 帳.項目["総支給額"].値 is not None and 帳.項目["差引支給額"].値 is not None


def test_人の標準報酬が空なら額を出さず足りない物を返す():
    x, 帳 = _計算(人の値=人(**{"社保.標準報酬": ""}))
    _止まった(x, 帳, "社保.標準報酬")


def test_日割の割る数が空で月の途中の入社なら額を出さず足りない物を返す():
    決 = 決まり(**{"日割.入退社": "暦日割", "日割.割る数": ""})
    x, 帳 = _計算(決=決, 人の値=人(**{"人.入社日": "2027-01-15"}))
    _止まった(x, 帳, "日割.割る数")
