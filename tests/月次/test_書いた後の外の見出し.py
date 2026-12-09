"""書く前の照らし（月次/書く手順を当てる.py の `_書いた後の外`）の管理表の見出しの形。値の行は持たない（見出しだけ）。

- 管理表の型の各タブ: 型の見出しは通す。型の `畳んだ列`（前の版で外した列）が残る見出しも通す＝読まず・書かず拒まない。
- 型に無い列が 1 つでも在る見出しは止める（その列の名を訳に出す）。
"""
import importlib.util
import sys
from pathlib import Path

import pytest

根 = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(根))
_spec = importlib.util.spec_from_file_location("月次_書く手順を当てる_見出しの試験", 根 / "月次" / "書く手順を当てる.py")
当 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(当)
from 管理表 import 管理表 as 表  # noqa: E402

_タブ = [t["タブ"] for t in 表.型()["タブ"]]


def _外(タブ, 頭):
    名, D = 当.型の口.Driveの名("管理表"), 表.Driveのタブ(タブ)
    return 当._書いた後の外(None, None, {}, {(名, D): {"名": 名, "タブ": D, "前": [], "後": [頭]}}, {})


@pytest.mark.parametrize("タブ", _タブ)
def test_型の見出しと畳んだ列の残る見出しは通す(タブ):
    assert _外(タブ, 表.見出し(タブ)) == []
    assert _外(タブ, 表.見出し(タブ) + 表.畳んだ列(タブ)) == []


@pytest.mark.parametrize("タブ", _タブ)
def test_型に無い列の在る見出しは止める(タブ):
    外 = _外(タブ, 表.見出し(タブ) + ["型に無い列"])
    assert len(外) == 1 and "型に無い列" in 外[0]
