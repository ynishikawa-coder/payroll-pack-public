"""反映済み の字の読みの試験（済 の 1 字だけが済）。値は全部作り物。
見出しの無い答え（分からない・その他）は前提の 振り分けの候補 に無い＝`答えを書く` が「選んだ見出しが候補に無い」で止める
（3_振り分け は畳んだタブ＝読まない・書かない）。"""
import sys
from pathlib import Path

根 = Path(__file__).resolve().parents[2]
if str(根) not in sys.path:
    sys.path.insert(0, str(根))
from 初期設定 import 質問と回答 as qa  # noqa: E402


def test_反映済みは済の1字だけ_表の字で受けても真偽で受けても同じ():
    assert qa._反映済みか(True) and qa._反映済みか("済") and qa._反映済みか(" 済 ")
    for 字 in ("まだ", "未", "済み", " 済 x", "", None, False):
        assert not qa._反映済みか(字) and qa.行で受ける("振り分け", {"反映済み": 字 or ""}).反映済み is False
