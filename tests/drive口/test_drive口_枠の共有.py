"""Sheets の 1 分の枠を同じ鍵の口たちで分け合う（窓ごとに数えると並ぶ窓の和が Google の 60 を越える穴＝2026-11-29）。"""
from __future__ import annotations

import subprocess
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from drive口 import _google, 開けない  # noqa: E402

_根 = Path(__file__).resolve().parents[2]


class _時計:
    def __init__(self):
        self.今 = 1000.0
        self.眠り = []

    def __call__(self):
        return self.今

    def 眠る(self, s):
        self.眠り.append(s)
        self.今 += s


def test_共有の記録を見る2つの口は枠を分け合う(tmp_path):
    """前（記録なし）＝口ごとに 3 まで打てて和が 6。後＝同じ記録の 2 口の和が 3 を越える打ちは待つ。"""
    時 = _時計()
    別々 = [_google._分の枠(3, 時計=時, 眠る=時.眠る) for _ in range(2)]
    for 枠 in 別々:
        for _ in range(3):
            枠.待つ()
    assert 時.眠り == []   # 記録なしは分け合わない（並ぶ窓の和が枠を越える形）

    記録 = str(tmp_path / "枠.log")
    甲, 乙 = (_google._分の枠(3, 時計=時, 眠る=時.眠る, 共有の記録=記録) for _ in range(2))
    甲.待つ(); 甲.待つ(); 乙.待つ()
    assert 時.眠り == []
    乙.待つ()   # 4 つ目＝甲の 2 と乙の 1 を合わせて数え、最初の打ちから 60 秒まで待つ
    assert 時.眠り == [60.0]


def test_60秒より前の打ちは数えず_壊れた行は飛ばす(tmp_path):
    時 = _時計()
    記録 = tmp_path / "枠.log"
    記録.write_text(f"{時.今 - 61!r}\n壊れた\n{時.今 - 1!r}\n", encoding="utf-8")
    枠 = _google._分の枠(2, 時計=時, 眠る=時.眠る, 共有の記録=str(記録))
    枠.待つ()
    assert 時.眠り == []
    枠.待つ()
    assert 時.眠り == [pytest.approx(59.0)]
    assert len(記録.read_text(encoding="utf-8").split()) == 2   # 古い打ちと壊れた行は書き直しで落ちる


def test_ほかのprocessの打ちも数える(tmp_path):
    """別の process（並ぶ窓）が打った分を、この process の口が数えて待つ。"""
    記録 = str(tmp_path / "枠.log")
    子 = ("import sys; sys.path.insert(0, sys.argv[1]); from drive口 import _google; "
          "枠 = _google._分の枠(3, 共有の記録=sys.argv[2], 眠る=lambda s: sys.exit(9)); "
          "[枠.待つ() for _ in range(3)]")
    subprocess.run([sys.executable, "-c", 子, str(_根), 記録], check=True, timeout=60)

    眠り = []

    class _止める(Exception):
        pass

    def 眠る(s):
        眠り.append(s)
        raise _止める

    枠 = _google._分の枠(3, 眠る=眠る, 共有の記録=記録)
    with pytest.raises(_止める):
        枠.待つ()
    assert len(眠り) == 1 and 0 < 眠り[0] <= 60


def test_記録の道は持ち主の名を出さず_同じ鍵は同じ道():
    甲 = _google.共有の記録の道({"client_email": "作り物@例.invalid"})
    assert "作り物" not in 甲 and "例" not in 甲
    assert 甲 == _google.共有の記録の道({"client_email": "作り物@例.invalid"})
    assert 甲 != _google.共有の記録の道({"client_email": "別@例.invalid"})
    with pytest.raises(開けない):
        _google.共有の記録の道({})
