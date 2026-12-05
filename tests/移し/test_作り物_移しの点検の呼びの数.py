"""移しの点検が作り物の Drive のシートを読む回数を数字で見張る（増えたら赤）。

前（main 64cdd5b・作り物の事務所 1 社・月 1 つ）は シートの呼び 87 回（タブを並べる 30・表を読む 57）で、
点検と部品が同じタブを何度も読んでいた。点検は 1 回の中で同じ物を 2 度読まず、シートごとに要るタブをまとめて 1 回で読む。
呼びの数は 作り物のDrive.呼びの数()（外から呼ばれた口だけを数える）で見る。
同じ範囲を 2 度読まない事は口と範囲ごとに見るので、ここで読んだ範囲だけを記録する。
"""
import collections
import importlib.util
from pathlib import Path

根 = Path(__file__).resolve().parents[2]
_spec = importlib.util.spec_from_file_location("移しの点検の試験_呼びの数", 根 / "tests" / "移し" / "test_作り物_移しの点検.py")
t = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(t)

前のシートの呼び = 87   # main 64cdd5b の数（記録として置く・下の上限と比べる）
シートの呼びの上限 = 13   # 今の数。増えたら赤（減ったらここを下げる）
シートの呼び = ("タブを並べる", "表を読む", "表をまとめて読む")


def _数えて点検する():
    d, r = t._事務所(月の表=("2099.03支給（2月分）",))
    読んだ = collections.Counter()
    中 = [0]
    for 名 in シートの呼び:
        元 = getattr(d, 名)

        def 包み(*a, _元=元, _名=名, **k):
            if not 中[0]:
                if _名 == "表をまとめて読む":
                    for x in a[1]:
                        読んだ[(a[0], x, k.get("式で", False))] += 1
                elif _名 == "表を読む":
                    読んだ[(a[0], a[1], k.get("式で", False))] += 1
                else:
                    読んだ[(a[0], "タブの並び", False)] += 1
            中[0] += 1
            try:
                return _元(*a, **k)
            finally:
                中[0] -= 1
        setattr(d, 名, 包み)
    d.呼びを数え直す()
    res = t.点.点検(d, r)
    数 = {k: v for k, v in d.呼びの数().items() if k in シートの呼び}
    return res, 数, 読んだ


def test_点検のシートの呼びは上限を超えない():
    res, 数, _ = _数えて点検する()
    assert t.点.誤りの数(res) == 0   # 答えは前と同じ（作り物の事務所は外れが無い）
    合計 = sum(数.values())
    assert 合計 <= シートの呼びの上限 < 前のシートの呼び, dict(数)


def test_点検は同じ範囲とタブの並びを2度読まない():
    _, _, 読んだ = _数えて点検する()
    assert [k for k, v in 読んだ.items() if v > 1] == []


def test_シートごとに表をまとめて読む():
    _, 数, _ = _数えて点検する()
    assert 数["表をまとめて読む"] >= 1
    assert 数["表を読む"] <= 3, dict(数)   # 先に読めない物（事務所の物を引く前の既定・一覧の値と式）だけ
