"""月次/答えの書き戻しを当てる: 振り分けの書き戻しの返りを当て、照らして済にする 1 つの命令の筋（全部か無しか）。
Drive・組む口・当てる口・照らす口は作り物に差し替える（本物の Drive には触らない）。"""
import importlib.util
import sys
from pathlib import Path

import pytest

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



# ── 段まで当てる: 段の関所（③回答）→ 書き戻して当てる → 月の表の ③回答 の 済んだ日（作り物の Drive の月の表）──
_t = importlib.util.spec_from_file_location("月次_段の関所_試験の型", 根 / "tests" / "月次" / "test_段の関所.py")
関の試験 = importlib.util.module_from_spec(_t)
_t.loader.exec_module(関の試験)


def _月の表と差す(monkeypatch, 行, 返り):
    from drive口.作り物 import 作り物のDrive
    口 = 作り物のDrive()
    p = 関の試験.会社の置き場(口, [行])
    呼ばれ = []
    monkeypatch.setattr(命, "書き戻して当てる", lambda 口, 置き場, 支給月, 今日: (呼ばれ.append(支給月), 返り)[1])
    return 口, p, 呼ばれ


@pytest.mark.parametrize("返り", [
    (0, {"手順": [], "書いた": [], "開いたまま": [], "赤": []}),                       # 書く行が 0
    (0, {"手順": 手順, "書いた": ["X-1"], "開いたまま": ["X-9"], "赤": [], "済にする": [{"鍵": "X-1"}]}),   # 開いたままの問いが在る
])
def test_段まで当てるは書く行が0でも開いたままの問いが在っても回答の済んだ日を書く(monkeypatch, 返り):
    """③ は 書き戻しを回した事（答えの無い人は計算で止まる＝月は止めない）。値は全部作り物。"""
    行 = 関の試験.行(d1="20990105", d2="20990110")
    口, p, 呼ばれ = _月の表と差す(monkeypatch, 行, 返り)
    code, out = 命.段まで当てる(口, p, "209901", "2099-01-20")
    assert code == 0 and 呼ばれ == ["209901"], out
    assert out["月の表"]["済んだ日"] == "③回答"
    [r] = 関の試験.月の行(口, p)
    assert r["③回答"] and r["④勤怠の締め"] == "" and r["②質問"] == "20990110"


def test_段まで当てるは質問が済んでいなければ書き戻しも済んだ日も書かず2で止める(monkeypatch):
    口, p, 呼ばれ = _月の表と差す(monkeypatch, 関の試験.行(d1="20990105"), (0, {"赤": []}))
    code, out = 命.段まで当てる(口, p, "209901", "2099-01-20")
    assert code == 2 and "前の段が済んでいない" in out["赤"][0] and 呼ばれ == []
    assert not 関の試験.月の行(口, p)[0]["③回答"]


def test_段まで当てるは前の形で済みの月を飛ばし何も書かない(monkeypatch):
    行 = 関の試験.行(止まり=関の試験.表.前の形で済み)
    口, p, 呼ばれ = _月の表と差す(monkeypatch, 行, (0, {"赤": []}))
    code, out = 命.段まで当てる(口, p, "209901", "2099-01-20")
    assert code == 0 and out["飛ばした"] and 呼ばれ == []
    assert 関の試験.月の行(口, p) == [行]


def test_段まで当てるは書き戻しが赤なら回答の済んだ日を書かない(monkeypatch):
    行 = 関の試験.行(d1="20990105", d2="20990110")
    口, p, 呼ばれ = _月の表と差す(monkeypatch, 行, (2, {"赤": ["X-2: 社員 へは書かない"]}))
    code, out = 命.段まで当てる(口, p, "209901", "2099-01-20")
    assert code == 2 and out["赤"] == ["X-2: 社員 へは書かない"] and "月の表" not in out
    assert not 関の試験.月の行(口, p)[0]["③回答"]


def test_段まで当てるは合わない行が残れば回答の済んだ日を書かない(monkeypatch):
    """③ は 合わない 行が残らずに終わった時だけ書く（返りの 月の表 に 書かなかった の訳）。"""
    行 = 関の試験.行(d1="20990105", d2="20990110")
    口, p, 呼ばれ = _月の表と差す(monkeypatch, 行, (0, {"手順": [], "書いた": [], "赤": [], "合わない": [{"鍵": "X-3"}]}))
    code, out = 命.段まで当てる(口, p, "209901", "2099-01-20")
    assert code == 0 and 呼ばれ == ["209901"] and "合わない行が 1 残る" in out["月の表"]["書かなかった"], out
    assert not 関の試験.月の行(口, p)[0]["③回答"]
