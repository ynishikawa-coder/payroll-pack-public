"""_振り分けを書く（月次/答えの書き戻し.py）の行の読みの試験。作り物の顧客（作り物の自社）の値だけ（Drive に触らない）。

- 振り分けたち を渡さない（None）は「行が 0 件」と読まず止める。
- 保険料の月で書く記録の徴収の月は、計算のルールの会社の段の行のうち答えの月に効いている行で読む（一番新しい行でない・会社のタブは読まない）。
- 確定した勤怠の関所が退けた答えの問いの番号が空なら、黙って書かず全部か無しで赤。
"""
import importlib.util
import sys
from pathlib import Path

import pytest

根 = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(根))
import 月次  # noqa: E402
import 作り物の顧客ID as 顧客  # noqa: E402

_s = importlib.util.spec_from_file_location("書き戻しの行_試験の例", 根 / "tests" / "月次" / "月次_試験の例.py")
例 = importlib.util.module_from_spec(_s)
_s.loader.exec_module(例)
書 = 月次._書き戻し()
答 = 書.質問と回答

顧, 月 = 顧客.自社, "2099-02"


# ---------------------------------------------------------------- 振り分けたち を渡さない

def test_振り分けたちを渡さなければ止める_空の並びは書く物が無い():
    with pytest.raises(書.書き戻しの誤り, match="振り分けたち を渡されていない"):
        書._振り分けを書く(None, 顧, 月, 今日="2099-02-01")
    assert 書._振り分けを書く([], 顧, 月, 今日="2099-02-01") == {"手順": [], "書いた": [], "開いたまま": [], "赤": []}
