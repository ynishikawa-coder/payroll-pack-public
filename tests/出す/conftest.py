"""tests/出す の共通の作り物: 段の関所は通す（ここの試験は出す の中身を見る物）。

出口/出す.py は書く前に 月次/段の関所.py の `入る(口, 会社の置き場, 支給年月, 回)` を通る（本番開始支給月より前は飛ばし、
月の表の 止まり が 止めた なら止める）。ここの試験は関所の中身を見ないので、関所は通った事にする（関所の照らしは 月次/段の関所.py の 調べる 1 か所）。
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
