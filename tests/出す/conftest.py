"""tests/出す の共通の作り物: 段の関所は通す（ここの試験は出す の中身を見る物）。

出す（書く時）は書く前に 月次/段の関所.py の 入る（段 2）を通る。ここの作り物の管理表は 7_段 の行を持たないので、
関所は通った事にする。関所が止める事（7_段 が無い・前の段が済んでいない時に出す が何も書かない）は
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
