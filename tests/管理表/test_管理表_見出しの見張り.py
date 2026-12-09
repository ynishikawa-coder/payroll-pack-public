"""見張り: 管理表/型.json のタブの形（1 列目と鍵の先頭が顧客ID・型の版を持たない）。"""
import json
from pathlib import Path

ここ = Path(__file__).resolve().parent
_型の場所 = ここ.parent.parent / "管理表" / "型.json"


def _型():
    return json.loads(_型の場所.read_text(encoding="utf-8"))


# 見出しの並びが型.json の列の順のままかの照らしは畳んだ（管理表.全部の見出し と同じ内包を試験に写すだけ＝守る物なし）。
# 見出しを型の列の順で書く振る舞いは test_管理表_今のタブを必ず受ける.py::test_値の無いタブは空の並びで渡せば見出しを置く が守る。


def test_どのタブも1列目と鍵の先頭が顧客ID():
    assert "版" not in _型()   # 型の版はパックの版の印 1 つ（型.json に持たない）
    for t in _型()["タブ"]:
        if t["タブ"] == "既定":   # 既定は事務所の 項目 の表＝会社の行を持たない（鍵も顧客ID も無い）
            assert "鍵" not in t and "顧客ID" not in {c["名"] for c in t["列"]}
            continue
        assert t["列"][0]["名"] == "顧客ID", t["タブ"]
        assert t["鍵"][0] == "顧客ID", t["タブ"]
        assert set(t["鍵"]) <= {c["名"] for c in t["列"]}, t["タブ"]


def test_畳んだ列は今の列と重ならない():
    """畳んだ列（前の版で外した列）は今の列に無い名だけ＝除いて比べても今の列を落とさない。"""
    for t in _型()["タブ"]:
        畳んだ = t.get("畳んだ列", [])
        assert len(set(畳んだ)) == len(畳んだ), t["タブ"]
        assert not set(畳んだ) & {c["名"] for c in t["列"]}, t["タブ"]
