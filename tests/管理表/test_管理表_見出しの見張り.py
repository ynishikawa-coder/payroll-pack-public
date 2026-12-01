"""見張り: 管理表の タブの見出しの並びは 管理表/型.json の「列」の順そのまま（試験の側に並びを写さない＝正本は型.json 1 つ）。"""
import importlib.util
import json
from pathlib import Path

ここ = Path(__file__).resolve().parent
_型の場所 = ここ.parent.parent / "管理表" / "型.json"
_spec = importlib.util.spec_from_file_location("管理表_試験", ここ.parent.parent / "管理表" / "管理表.py")
管理表 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(管理表)


def _型():
    return json.loads(_型の場所.read_text(encoding="utf-8"))


def test_見出しの並びは型の列の順のまま():
    型 = _型()
    並び = {t["タブ"]: [c["名"] for c in t["列"]] for t in 型["タブ"]}
    assert "版" not in 型 and "版" not in 管理表.型()   # 型の版はパックの版の印 1 つ（型.json に持たない）
    assert 管理表.全部の見出し() == 並び
    for 名, 列たち in 並び.items():
        assert 管理表.見出し(名) == 列たち


def test_どのタブも1列目と鍵の先頭が顧客ID():
    for t in _型()["タブ"]:
        if t["タブ"] == "既定":   # 既定は事務所の 項目 の表＝会社の行を持たない（鍵も顧客ID も無い）
            assert "鍵" not in t and "顧客ID" not in {c["名"] for c in t["列"]}
            continue
        assert t["列"][0]["名"] == "顧客ID", t["タブ"]
        assert t["鍵"][0] == "顧客ID", t["タブ"]
        assert set(t["鍵"]) <= {c["名"] for c in t["列"]}, t["タブ"]
