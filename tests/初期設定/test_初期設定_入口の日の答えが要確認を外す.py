"""入口の 結べない字 の問いの答え方。作り物の値だけ。

古い 3 タブの日の問いの道（初期設定/入口の文脈 の 日の答え）は畳んだ。日の答えは 月次/口.py の 答えを書く で
確定した勤怠へ書く。ここに残すのは 入口 の口が自分で持つ形だけ。
"""
import sys
from pathlib import Path

根 = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(根))

from 入口 import 口  # noqa: E402


def test_結べない字の答え方の例は3つだけ():
    for 型 in 口.読んだで外せる型:
        assert 口.区分の答え方の例(型).split("／") == [
            "確かめた（勤怠に足す物は無い）", "足す物がある（日付と時刻・区分を補足に書く）", "原本を送る"]
