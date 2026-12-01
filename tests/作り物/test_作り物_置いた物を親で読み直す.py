"""見張り: 出す は 2_出す物 へ置いた後に親のフォルダを読み直し、同じ名が 1 件だけ・その id が返った id と同じ時だけ置けたと言う。値は作り物だけ。

根: 出口/出す.py の _置く は ファイルを置く・シートを作る が返した id を置けた証にし、親を読み直さなかった
（同じ名が 2 つ出来た・親に出来なかった口でも「出した」と返し、管理表へ書いた）。
注入: 作り物の Drive の シートを作る を (1) 同じ名を 2 つ作る (2) 別の親へ作る 口に替えて出す。どちらも 出した=False・exit 2・
管理表の 出した物 に行が足されない事。素の口では今までどおり出せる事。
"""
import sys
from pathlib import Path

import pytest

根 = Path(__file__).resolve().parents[2]
for p in (根 / "tests" / "出す", 根 / "tests" / "給与エージェント", 根):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))

import test_出す as 試  # noqa: E402
from 管理表 import 管理表 as 管理表の型  # noqa: E402


def _二つ作る(口):
    素 = 口.シートを作る

    def 作る(親id, 名, タブたち=None):
        素(親id, 名, タブたち)   # 同じ名をもう 1 つ（実の Drive は名で重なりを止めない）
        return 素(親id, 名, タブたち)
    口.シートを作る = 作る


def _別の親へ作る(口, 置き場):
    素 = 口.シートを作る
    よそ = 口.フォルダを作る(口.根を作る(), "よそ")

    def 作る(親id, 名, タブたち=None):
        return 素(よそ if 親id == 置き場["2_出す物"] else 親id, 名, タブたち)
    口.シートを作る = 作る


def _出した物の行(口, 置き場):
    return 口.表を読む(置き場["管理表"], f"'{管理表の型.Driveのタブ('出した物')}'!A1:Z")


@pytest.mark.parametrize("壊す", ["二つ", "別の親"])
def test_置いた物が親に1件だけでなければ出したと言わず止まる(壊す):
    口, 置き場 = 試.置き場を作る(前の版=True)
    試.移せる(口)
    前 = _出した物の行(口, 置き場)
    _二つ作る(口) if 壊す == "二つ" else _別の親へ作る(口, 置き場)
    code, out = 試.出す.出す(口, 置き場, "2099-01", "給与", 回す=試.回す口())
    assert code == 2 and out["出した"] is False, out
    assert any("書く途中で止まった" in r and "親のフォルダ" in r for r in out["赤"]), out
    assert _出した物の行(口, 置き場) == 前   # 置けたと言っていない＝出した物 の行は足さない


def test_素の口なら置けて親に1件だけ在る():
    口, 置き場 = 試.置き場を作る(前の版=True)
    試.移せる(口)
    code, out = 試.出す.出す(口, 置き場, "2099-01", "給与", 回す=試.回す口())
    assert code == 0 and out["出した"] is True, out
    for x in out["置いた"]:
        assert 口.名で引く(置き場["2_出す物"], x["名"]) is not None
