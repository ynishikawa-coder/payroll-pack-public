"""振り分けの書き戻し（月次/答えの書き戻し.py）の行の読みの試験。作り物の顧客（作り物の自社）の値だけ（Drive に触らない）。

- 振り分けたち を渡さない（None）は「行が 0 件」と読まず止める。
- 保険料の月で書く記録の徴収の月は、計算のルールの会社の段の行のうち答えの月に効いている行で読む（一番新しい行でない・会社のタブは読まない）。
- 確定した勤怠の関所が退けた答えの問いの番号が空なら、黙って書かず全部か無しで赤。
"""
import importlib.util
import json
import subprocess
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
        書.振り分けの書き戻し(None, 顧, 月, 今日="2099-02-01")
    assert 書.振り分けの書き戻し([], 顧, 月, 今日="2099-02-01") == {"手順": [], "書いた": [], "開いたまま": [], "赤": []}


def test_口に振り分けたちをnullで渡すと赤で2で終わる():
    入力 = {"振り分けたち": None, "顧客ID": 顧, "支給月": 月, "今日": "2099-02-01"}
    p = subprocess.run([sys.executable, str(根 / "月次" / "答えの書き戻し.py")], input=json.dumps(入力, ensure_ascii=False),
                       capture_output=True, text=True)
    assert p.returncode == 2, p.stdout + p.stderr
    assert not p.stderr   # 入力の欠けを traceback にせず、従来どおり JSON の赤で返す
    out = json.loads(p.stdout)
    assert out["手順"] == [] and any("振り分けたち を渡されていない" in t for t in out["赤"]), out



