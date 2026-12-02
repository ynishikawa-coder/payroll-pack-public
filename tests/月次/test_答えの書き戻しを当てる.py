"""月次/答えの書き戻しを当てる: 振り分けの書き戻しの返りを当て、照らして済にする 1 つの命令の筋（全部か無しか）。
Drive・組む口・当てる口・照らす口は作り物に差し替える（本物の Drive には触らない）。"""
import importlib.util
import sys
from pathlib import Path

根 = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(根))

_s = importlib.util.spec_from_file_location("月次_答えの書き戻しを当てる_試験", 根 / "月次" / "答えの書き戻しを当てる.py")
命 = importlib.util.module_from_spec(_s)
_s.loader.exec_module(命)

手順 = [{"する": "値を書く", "ファイル": "マスタ", "タブ": "4_支給控除の項目", "範囲": "K2", "値": [["入らない"]], "書き方": "RAW"}]


def _差す(monkeypatch, 組んだ):
    呼ばれ = []
    monkeypatch.setattr(命, "読んで組む", lambda 口, 置き場, 支給月, 今日: 組んだ)
    monkeypatch.setattr(命.当てる口, "当てる", lambda 口, 置き場, 入力:
                        (呼ばれ.append(("当てる", 入力["書く手順"])), (0, {"当てた": ["値を書く"], "残りの手順": []}))[1])
    monkeypatch.setattr(命.照らす口, "照らして当てる", lambda 口, 置き場, 今日:
                        (呼ばれ.append(("照らす", 今日)), (0, {"済にする": [{"鍵": "X-1"}], "合わない": [], "赤": []}))[1])
    return 呼ばれ


def test_赤が1つでも在れば何も書かず訳を全部出して止める(monkeypatch):
    呼ばれ = _差す(monkeypatch, {"手順": 手順, "書いた": ["X-1"], "開いたまま": [], "赤": ["X-2: 社員 へは書かない", "X-3: 額と読めない"]})
    code, out = 命.書き戻して当てる(None, {}, "2026-11", "2026-12-02")
    assert code == 2
    assert out["赤"] == ["X-2: 社員 へは書かない", "X-3: 額と読めない"]
    assert 呼ばれ == []


def test_赤が無ければ手順を当ててから照らして済にする(monkeypatch):
    呼ばれ = _差す(monkeypatch, {"手順": 手順, "書いた": ["X-1"], "開いたまま": [], "赤": []})
    code, out = 命.書き戻して当てる(None, {}, "2026-11", "2026-12-02")
    assert code == 0 and out["赤"] == []
    assert 呼ばれ == [("当てる", 手順), ("照らす", "2026-12-02")]
    assert out["当てた"] == ["値を書く"] and out["済にする"] == [{"鍵": "X-1"}]


def test_値が既に在り手順が空でも照らして済にする(monkeypatch):
    呼ばれ = _差す(monkeypatch, {"手順": [], "書いた": ["X-1"], "開いたまま": [], "赤": []})
    code, out = 命.書き戻して当てる(None, {}, "2026-11", "2026-12-02")
    assert code == 0
    assert 呼ばれ == [("照らす", "2026-12-02")]
    assert out["済にする"] == [{"鍵": "X-1"}]


def test_書く行が無ければ何もしない(monkeypatch):
    呼ばれ = _差す(monkeypatch, {"手順": [], "書いた": [], "開いたまま": [], "赤": []})
    assert 命.書き戻して当てる(None, {}, "2026-11", "2026-12-02")[0] == 0 and 呼ばれ == []


def test_日の形が崩れていれば止める(monkeypatch):
    呼ばれ = _差す(monkeypatch, {"手順": 手順, "書いた": ["X-1"], "開いたまま": [], "赤": []})
    code, out = 命.書き戻して当てる(None, {}, "2026-13", "2026-12-02")
    assert code == 2 and out["赤"] and 呼ばれ == []
