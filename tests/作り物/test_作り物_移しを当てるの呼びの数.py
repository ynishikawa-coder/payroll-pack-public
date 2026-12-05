"""見張り: 移しを当てる が Drive へ打つ頼みの数は、書く・消す・読む行の数で増えない（束ごとに 1 回）。
前: セル・足す行ごとに 表へ書く／表へ足す、消す行ごとに 行を消す（重なる記録 20 組で 61 回）。
後: シートごとに 表へまとめて書く 1 回・タブごとに 行をまとめて消す 1 回・読みはシートごとに 1 回（同じ 22 回）。
値は全部作り物（実の会社・人・額・id を持たない）。"""
import importlib.util
import json
from pathlib import Path

根 = Path(__file__).resolve().parent


def _読む(名, path):
    s = importlib.util.spec_from_file_location(名, path)
    m = importlib.util.module_from_spec(s)
    s.loader.exec_module(m)
    return m


T = _読む("移しを当てる_呼びの数の借り", 根 / "test_作り物_移しを当てる.py")
V = _読む("Driveの版_呼びの数の借り", 根 / "test_作り物_Driveの版.py")
当 = T.当


def _重なる記録(組の数):
    x = dict(顧客ID=T.顧客.自社, 記録日="2099-01-01", 社員ID="1", 項目="作り物の前の名", 新しい値="1")
    物 = []
    for i in range(組の数):
        y = dict(x, 社員ID=str(i + 1))
        物 += [y, y, dict(y, 新しい値="2"), dict(y, 新しい値="2")]   # 組ごとに 2 行が消える
    return 物


def _当てて数える(組の数):
    d, r = T.組._事務所(状態="", 変更=_重なる記録(組の数))
    計画 = T._計画(d, r)
    消す行 = sum(len(p["消す"]) for p in 計画.values())
    呼び: list[str] = []
    d.呼びを数え直す()
    当.当てる(T._呼びを数える(T._開く(d), 呼び), r, 計画, 今=T.今)
    return 消す行, 呼び, d.呼びの数()


def test_書く消す読むの頼みは行の数で増えない():
    少し, 呼び1, 数1 = _当てて数える(1)
    多い, 呼び20, 数20 = _当てて数える(20)
    assert (少し, 多い) == (2, 40)
    for 呼び in (呼び1, 呼び20):
        assert 呼び.count("表へまとめて書く") == 1 and 呼び.count("行をまとめて消す") == 1   # 束ごとに 1 回
        assert not {"表へ書く", "表へ足す", "行を消す"} & set(呼び)   # 1 つずつの書き・消しは打たない
    assert 呼び20 == 呼び1   # 消す行が 20 倍でも道具の頼みは同じ
    assert sum(数20.values()) == sum(数1.values())   # 作り物の Drive が受けた頼み（口の中の照らし・読み返しも数える）も同じ


def test_同じ範囲を2度読まない():
    d, r = T.組._事務所(状態="", 変更=_重なる記録(5))
    計画 = T._計画(d, r)
    シート = {x["_当て"]["シート"] for p in 計画.values() for 何 in 当.当てる種 for x in p.get(何, ())}
    消すシート = {x["_当て"]["シート"] for p in 計画.values() for x in p["消す"]}
    呼び: list[str] = []
    当.当てる(T._呼びを数える(T._開く(d), 呼び), r, 計画, 今=T.今)
    前 = 呼び[:呼び.index("表へまとめて書く")]
    assert 前.count("表をまとめて読む") == len(シート)   # 当てる前の照らしはシートごとに 1 回（控える前の版の照らしは置き場の口が別のタブを読む）
    assert 呼び.count("表をまとめて読む") == len(シート) + len(消すシート)   # 消した後の読み返しもシートごとに 1 回


def test_移行を完了するは控えと記録を回ごとに繰り返さない(capsys):
    d, r, *_ = V._移す値のある事務所()
    回 = []
    元 = V.当.当てる   # Driveの版 の試験が読んだ 移しを当てる（main が呼ぶ 当てる）を数える

    def 数える当てる(*a, **k):
        回.append(1)
        return 元(*a, **k)
    V.当.当てる = 数える当てる
    try:
        assert V._回す(d, r, "--当てる") == 0
    finally:
        V.当.当てる = 元
    capsys.readouterr()
    記録 = [x for x in T._記録(d) if json.loads(x["中身"])["道具"] == "道具/移しを当てる.py"]   # 版を書いた記録は別
    assert len(回) >= 2   # 標準の手順を 2 回以上当てる移行
    assert len(記録) == 1   # 前: 回ごとに 1 つ
    中 = json.loads(記録[0]["中身"])
    assert 中["状態"] == "済んだ" and len(中["控え"]) == len(set(中["控え"]))
