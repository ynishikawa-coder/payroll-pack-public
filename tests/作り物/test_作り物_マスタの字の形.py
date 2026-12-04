"""2_マスタ の字の形・6_住民税と委託の人の額 が 型.json に在り、選べる値が列ごとの正本 1 か所から読まれる事の見張り（作り物の値だけ）。"""
from 初期設定 import 型の口


def _マスタ():
    return 型の口.シートの型("マスタ")


def _タブ(名):
    return next(t for t in _マスタ()["タブ"] if t["タブ"] == 名)


def test_字の形は印と時間と日付とJSONと空の列を持つ():
    形 = _マスタ()["字の形"]
    assert 形["印"] == ["はい", "いいえ"]
    assert str(形["時間"]).startswith("H:MM")
    assert str(形["日付"]).startswith("YYYY-MM-DD")
    for 鍵 in ("JSON", "空の列"):
        assert str(形[鍵]).strip()


def _マスタの形():
    import importlib.util
    from pathlib import Path
    p = Path(__file__).resolve().parents[2] / "道具" / "移し" / "マスタの形.py"
    sp = importlib.util.spec_from_file_location("_マスタの形", p)
    m = importlib.util.module_from_spec(sp)
    sp.loader.exec_module(m)
    return m


def test_選べる値は列ごとの正本から読み_型jsonに写しを置かない():
    from 初期設定 import 段の解決
    from 芯 import 設定
    値 = _マスタの形().選べる値()
    for 列, e in 設定.部品の列().items():
        assert 値[("支給控除の項目", 列)] == tuple(e["選べる値"])
    assert 値[("変更の記録", "確かめ")] == 段の解決.確かめの語
    from 初期設定 import 対応表
    for 列 in ("種", "給与ソフトへ"):
        assert 値[("対応表", 列)] == 対応表.選べる値(列)
    芯の列 = {"支給控除の項目": set(設定.部品の列()), "変更の記録": {"確かめ"}, "対応表": {"種", "給与ソフトへ"}}
    for 名, 列たち in 芯の列.items():   # 正本が芯・段の解決・対応表の口に在る列は 型.json に写さない（変更の記録.仕事 は 型.json が正本）
        assert not [c["名"] for c in _タブ(名)["列"] if "選べる値" in c and c["名"] in 列たち]
    assert 値[("変更の記録", "仕事")] == tuple(next(c for c in _タブ("変更の記録")["列"] if c["名"] == "仕事")["選べる値"])
    for k, v in 値.items():
        assert len(v) == len(set(v)), k


def test_型jsonに芯の列の選べる値を写すと止まる(monkeypatch):
    m = _マスタの形()
    写し = {**_マスタ(), "タブ": [
        {**t, "列": [{**c, "選べる値": ["入る", "入らない"]} if c["名"] == "割増の基礎" else c for c in t["列"]]}
        if t["タブ"] == "支給控除の項目" else t for t in _マスタ()["タブ"]]}
    monkeypatch.setattr(m.型の口, "シートの型", lambda 役: 写し)
    import pytest
    with pytest.raises(ValueError, match="写し"):
        m.選べる値()


def test_住民税と委託のタブ():
    assert "住民税と委託" in 型の口.マスタのタブたち()
    タブ = _タブ("住民税と委託")
    名たち = [列["名"] for 列 in タブ["列"]]
    for 名 in タブ["要る列"]:
        assert 名 in 名たち
    種 = next(列 for 列 in タブ["列"] if 列["名"] == "種")
    assert set(種["選べる値"]) == {"住民税.6月分", "住民税.7月以降", "委託の人の額"}
