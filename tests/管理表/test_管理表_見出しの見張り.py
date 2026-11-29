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
    assert 管理表.型()["版"] == 型["版"]
    assert 管理表.全部の見出し() == 並び
    for 名, 列たち in 並び.items():
        assert 管理表.見出し(名) == 列たち


def test_どのタブも1列目と鍵の先頭が顧客ID():
    for t in _型()["タブ"]:
        assert t["列"][0]["名"] == "顧客ID", t["タブ"]
        assert t["鍵"][0] == "顧客ID", t["タブ"]
        assert set(t["鍵"]) <= {c["名"] for c in t["列"]}, t["タブ"]
