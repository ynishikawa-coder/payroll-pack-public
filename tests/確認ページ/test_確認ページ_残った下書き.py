"""配らずに終わった月に残った下書きを 9_履歴 へ移すだけの口（確認ページ.残った下書きを移す・D3）。作り物の値だけ。

防ぐ故障: 答えが全部そろって配らずに終わった月の `下書き_確認ページ_…` が置き場に残り、次の月の確認と見分けられない。
移す口が無いので窓が手で名を組んだ（消す日・置き場の違い）。
"""
import importlib.util
from pathlib import Path

import pytest

根 = Path(__file__).resolve().parents[2]
_s = importlib.util.spec_from_file_location("確認ページ_残った下書き", 根 / "確認ページ" / "確認ページ.py")
口 = importlib.util.module_from_spec(_s)
_s.loader.exec_module(口)

組, 支 = "作り物の組", "2099.04支給"
今日 = "2099-04-10"
消す日 = "2099-05-31"


def _名(v, 下書き=False, 組=組, 支=支, 枚=None):
    n = 口.名(組, 支, v, 下書き=下書き)
    return n[:-len(".html")] + f"-{枚}.html" if 枚 else n   # 枚＝前に分けて作った頃の名（今は作らない）


@pytest.mark.parametrize("名, 移すか", [
    (_名(2, 下書き=True), True),
    (_名(3, 下書き=True, 枚=2), True),
    (_名(1), False),                                  # 配った版は動かさない（配り直しは 配る手順）
    (_名(2, 下書き=True, 組="ほかの作り物の組"), False),  # ほかの組
    (_名(2, 下書き=True, 支="2099.05支給"), False),       # ほかの月
    ("事務所のルール.md", False),
])
def test_同じ組と月の下書きだけを消す名で9_履歴へ移す(名, 移すか):
    r = 口.残った下書きを移す(組, 支, [名], 今日)
    if 移すか:
        assert r["移す"] == [{"する": "移す", "元": 口.置き場(組, 支) + 名, "先": 口._表の所(組, 1) + 口.消す名(消す日, 名)}]
        assert r["移す"][0]["先"].split("/")[-1] == f"消す_{消す日}_{名}"
    else:
        assert r["移す"] == []


def test_返すのは移す手順だけ():
    r = 口.残った下書きを移す(組, 支, [_名(1), _名(2, 下書き=True)], 今日)
    assert set(r) == {"移す"} and {x["する"] for x in r["移す"]} == {"移す"}


@pytest.mark.parametrize("今ある名, 今日の字", [
    ("一つの字", 今日), ([{"name": "x"}], 今日), ([_名(2, 下書き=True)], "2099/04/10"),
])
def test_形の外は止める(今ある名, 今日の字):
    with pytest.raises(ValueError):
        口.残った下書きを移す(組, 支, 今ある名, 今日の字)


def test_配る手順の下書きの移しと同じ名と先():
    今 = [_名(1), _名(2, 下書き=True)]
    h = f'<!doctype html>\n<input type="hidden" name="__版__" value="{口.版の字(支, 2)}">'
    配る = 口.配る手順(組, 支, (_名(2), h), 今, [], 今日)
    下書きの移し = [x for x in 配る["移す"] if "下書き_" in x["元"]]
    assert 下書きの移し == 口.残った下書きを移す(組, 支, 今, 今日)["移す"]
