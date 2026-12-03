"""tests/出す の共通の作り物: 段の関所は通す（ここの試験は出す の中身を見る物）。

出す（書く時）は書く前に 月次/段の関所.py の 入る（計算は ⑤計算・--締める と賞与は ④勤怠の締め）を通る。ここの試験は関所の中身を見ないので、
関所は通った事にする。関所が本番対象外・手動停止・前の形で済みを見分ける事は
tests/月次/test_段の関所.py が本物の関所で確かめる。
"""
import sys
from pathlib import Path

import pytest

根 = Path(__file__).resolve().parents[2]
if str(根) not in sys.path:
    sys.path.insert(0, str(根))


@pytest.fixture(autouse=True)
def _段の関所は通す(monkeypatch):
    from 月次 import 段の関所 as 関
    monkeypatch.setattr(関, "入る", lambda *a, **k: None)
