"""見張り: 出す の返り（JSON）に、その回が従った決まり（パックの版と、読んだ 給与のルール.md・作業のルール.md の中身の指紋）が載る。
値は作り物だけ。

根: 出口/出す.py は出した物の名・版・リンクだけを返し、どの決まりで計算した結果かを残さなかった（前の決まり「作業の記録に
従った決まりを残す」の行き先が無い）。決まりの md は後から書き換わる＝出した後には、どの版の決まりで出したかを辿れない。
決め: パックは返りに 従った決まり を載せる（中身は載せず指紋だけ・会社の語を出さない）。作業の記録へ置くのは殻（〔口: 記録を置く〕）。
注入: 置き場から 1 命令で回す → 従った決まり がパックの版と 2 つの md の指紋を持つ。md の 1 字を変えると指紋が変わる。
"""
import hashlib
import importlib.util
import json
import sys
from pathlib import Path

根 = Path(__file__).resolve().parents[2]
for p in (根 / "tests" / "出す", 根 / "tests" / "計算", 根 / "tests" / "集計", 根 / "tests" / "月次", 根):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))

_s = importlib.util.spec_from_file_location("従った決まり_頭から終わりまで", 根 / "tests" / "出す" / "test_出す_頭から終わりまで.py")
頭 = importlib.util.module_from_spec(_s)
_s.loader.exec_module(頭)
置, 手, 出す = 頭.置, 頭.手, 頭.出す
from 出口 import 版の口  # noqa: E402  出す が読む口と同じ 1 つの正本（git の版の印・読めない時だけ CHANGELOG）


def _指紋(字: str) -> str:
    return "sha256:" + hashlib.sha256(字.encode("utf-8")).hexdigest()[:16]


def _回す(monkeypatch, capsys, 会社の値):
    import drive口
    from 月次 import 段の関所 as 関
    monkeypatch.setattr(関, "入る", lambda *a, **k: None)   # 段の関所は通す（tests/出す/conftest.py と同じ・関所は tests/月次 が確かめる）
    d, 根id, _ = 置._事務所(("2027.02支給（1月分）",), 年=2027, 会社の値=会社の値)
    monkeypatch.setattr(drive口, "開く", lambda **_: d)
    code = 出す.main(["--会社", 手.会社, "--支給年月", "202702", "--回", "給与", "--根", 根id])
    out = json.loads(capsys.readouterr().out)
    assert code == 0 and out["出した"] is True, out
    return out


def test_返りに従った決まりがパックの版と2つのmdの指紋で載る(monkeypatch, capsys):
    値 = 頭._会社の値()
    out = _回す(monkeypatch, capsys, 値)
    assert out["従った決まり"] == {"パックの版": 版の口.パックの版(),
                               "給与のルール": _指紋(値["給与のルール"]), "作業のルール": _指紋(値["作業のルール"])}, out


def test_mdを1字変えると指紋が変わる(monkeypatch, capsys):
    a = _回す(monkeypatch, capsys, 頭._会社の値())["従った決まり"]
    値 = 頭._会社の値()
    値["作業のルール"] += "\n"
    b = _回す(monkeypatch, capsys, 値)["従った決まり"]
    assert a["給与のルール"] == b["給与のルール"] and a["作業のルール"] != b["作業のルール"]
