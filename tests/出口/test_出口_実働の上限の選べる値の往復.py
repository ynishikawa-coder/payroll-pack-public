"""出口/関所.py の 出口.実働の上限 の選べる値（芯/設定の表.json の 芯の外で読む名の形 を 芯の設定.選べる値 で読む）と、
初期設定/項目.json の新しい字（値の形＝選べる値・選択肢）が往復で同じ並びか（段2 窓10d・書く側の往復の試験）。
関所が分ける語（なし・所定）が選べる値の中に在る事も見る（消えると頭打ちを黙って飛ばすか、全部を止める）。値は作り物だけ。
"""
import importlib.util
from pathlib import Path

from 芯 import 設定 as 芯の設定

根 = Path(__file__).resolve().parents[2]
_spec = importlib.util.spec_from_file_location("試験_型の口_出口", 根 / "初期設定" / "型の口.py")
型の口 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(型の口)

名 = "出口.実働の上限"


def test_芯の選べる値と項目の選択肢が往復で同じ():
    芯 = 芯の設定.選べる値(名)
    assert 芯
    assert 型の口.項目の値の形(名) == "選べる値"
    assert tuple(型の口.項目の選択肢(名)) == tuple(芯)


def test_関所が分ける語は選べる値の中():
    assert {"なし", "所定"} <= set(芯の設定.選べる値(名))
