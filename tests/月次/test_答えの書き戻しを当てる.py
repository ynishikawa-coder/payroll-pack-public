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
    monkeypatch.setattr(命.照らす口, "照らして当てる", lambda 口, 置き場, 今日, **kw:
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


def test_実際の済マーク保存が中断しても保存済みと残りを返して再開できる(monkeypatch):
    spec = importlib.util.spec_from_file_location("済の保存_作り物", 根 / "tests" / "月次" / "test_反映済みを照らす.py")
    fixture = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(fixture)
    d, p, qa本 = fixture._会社()
    write = d.表へ書く
    calls = 0

    def 二つ目で止める(fid, area, values, **kw):
        nonlocal calls
        if fid == qa本:
            calls += 1
            if calls == 2:
                raise KeyboardInterrupt("作り物の2件目の反映済み保存中断")
        return write(fid, area, values, **kw)

    # 値は実物に保存済み。計画だけを読戻しの段階にし、実際のQA読戻しと保存を通す。
    monkeypatch.setattr(命, "読んで組む", lambda *_: {"手順": [], "書いた": ["Q1"], "開いたまま": [],
        "赤": [], "反映する範囲": [], "未解決": []})
    monkeypatch.setattr(d, "表へ書く", 二つ目で止める)
    code, out = 命.書き戻して当てる(d, p, "2099-01", "2099-01-12")
    assert code == 2 and len(out["当てた"]) == 1 and len(out["残りの手順"]) == 2, out
    assert fixture._振り(d, qa本)[1][fixture.振り頭.index("反映済み")] == "済"
    monkeypatch.setattr(d, "表へ書く", write)
    code, again = 命.書き戻して当てる(d, p, "2099-01", "2099-01-12")
    assert code == 0 and len(again["当てた"]) == 2 and not again["残りの手順"], again
    assert [r[fixture.振り頭.index("反映済み")] for r in fixture._振り(d, qa本)[1:]] == ["済", "", "済", "済", "", "", "済"]


def test_待ちの読戻しだけが残る時も照らし_値を書いたとは返さない(monkeypatch):
    範囲 = [{"段": "人", "対象": "0001", "項目": "社保.標準報酬", "適用": {"単位": "継続"}}]
    呼ばれ = _差す(monkeypatch, {"手順": [], "書いた": [], "開いたまま": [], "赤": [],
                              "反映する範囲": [{"問いの鍵": "X-1", "確認範囲": 範囲}]})
    code, out = 命.書き戻して当てる(None, {}, "2026-11", "2026-12-02")
    assert code == 0 and out["書いた"] == []
    assert 呼ばれ == [("照らす", "2026-12-02")] and out["済にする"] == [{"鍵": "X-1"}]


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
def test_書く行が0または開いた問いが在るだけで回答完了にしない(monkeypatch, 返り):
    """実行したという事実と、全対象の反映確認を分ける。"""
    行 = 関の試験.行(d1="20990105", d2="20990110")
    口, p, 呼ばれ = _月の表と差す(monkeypatch, 行, 返り)
    code, out = 命.段まで当てる(口, p, "209901", "2099-01-20")
    assert code == 0 and 呼ばれ == ["209901"], out
    assert out["管理表更新"] == "完了"
    [r] = 関の試験.月の行(口, p)
    assert r["③回答"] == "" and r["④勤怠の締め"] == "" and r["②質問"] == "20990110"
    assert r["回答・設定反映"] != "完了" and r["状態更新日時"]


def test_旧質問日が空でも書き戻しを回して現物で状態を判定する(monkeypatch):
    口, p, 呼ばれ = _月の表と差す(monkeypatch, 関の試験.行(d1="20990105"), (0, {"赤": []}))
    code, out = 命.段まで当てる(口, p, "209901", "2099-01-20")
    assert code == 0 and 呼ばれ == ["209901"] and out["管理表更新"] == "完了"
    assert not 関の試験.月の行(口, p)[0]["③回答"]


def test_内側の管理表未完了は別の月の再開根拠も保持して返す(monkeypatch):
    from 月次 import 月の表 as 月
    pending = {"赤": ["作り物の管理表保存中断"], "管理表更新": "未完了", "結果保存": "完了",
               "保存した根拠": {"作り物の保存済みの参照": "作り物の原本"},
               "同期が止まった月": {"支給年月": "209902", "回": "月"},
               "未同期の月": [{"支給年月": "209902", "回": "月"}],
               "再開": "作り物の根拠で管理表だけ同期", "再開記録が未保存の場合": "保存した根拠をそのまま渡す"}
    d, p, calls = _月の表と差す(monkeypatch, 関の試験.行(), (2, pending.copy()))
    monkeypatch.setattr(月, "状態を更新する", lambda *a, **k: pytest.fail("内側の未保存根拠を外側の空同期で上書きした"))
    before = set(d.物)
    code, out = 命.段まで当てる(d, p, "209901", "2099-01-20")
    assert code == 2 and calls == ["209901"] and not out["全体完了"]
    assert all(out[k] == v for k, v in pending.items())
    assert set(d.物) == before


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
    assert code == 2 and out["赤"] == ["X-2: 社員 へは書かない"] and out["管理表更新"] == "完了"
    row = 関の試験.月の行(口, p)[0]
    assert not row["③回答"] and "X-2" in row["残件"]


def test_段まで当てるは合わない行が残れば回答の済んだ日を書かない(monkeypatch):
    """合わない行を返し、再読した反映先が確認できない間は回答完了にしない。"""
    行 = 関の試験.行(d1="20990105", d2="20990110")
    口, p, 呼ばれ = _月の表と差す(monkeypatch, 行, (0, {"手順": [], "書いた": [], "赤": [], "合わない": [{"鍵": "X-3"}]}))
    code, out = 命.段まで当てる(口, p, "209901", "2099-01-20")
    assert code == 0 and 呼ばれ == ["209901"] and out["合わない"] == [{"鍵": "X-3"}], out
    row = 関の試験.月の行(口, p)[0]
    assert not row["③回答"] and row["回答・設定反映"] != "完了"
