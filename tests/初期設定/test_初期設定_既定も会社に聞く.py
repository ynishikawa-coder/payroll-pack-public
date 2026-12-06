"""事務所の既定に頼る項目も会社への問いに（2026-12-04 オーナー）。作り物の値だけ。

決まり:
- 会社の決まりの正本はマスタ 1 つ。事務所の既定に値が在る項目も、会社の欄が空なら会社への問いにする。
- 問いの 1 つ目の選択肢は「事務所の既定どおり（<既定の値>）」で、選んだ答えは既定の値をマスタの会社の欄へ書く。
- 会社の決まりの md は読まない（設問・毎月の答えの書き戻しのどれも md を入力に取らない）。
"""
import ast
import importlib.util
import inspect
import sys
from pathlib import Path

根 = Path(__file__).resolve().parents[2]
if str(根) not in sys.path:
    sys.path.insert(0, str(根))

import 始める入力の作り物 as 始める入力  # noqa: E402
import 質問と回答の作り物 as 作り物  # noqa: E402
from 初期設定 import 設問  # noqa: E402


def _読む(名, 道):
    s = importlib.util.spec_from_file_location(名, 道)
    m = importlib.util.module_from_spec(s)
    s.loader.exec_module(m)
    return m


集め = _読む("初期設定_決まりを集める_既定も聞く", 根 / "初期設定" / "決まりを集める.py")
頁 = _読む("確認ページ_既定も聞く", 根 / "確認ページ" / "確認ページ.py")
C = "作り物の会社"
月 = "2099.04支給"
名 = "日割.形"
既定 = "欠けた日を引く"


def _入力():
    return 始める入力.入力(事務所=[{"項目": 名, "今の値": 既定, "適用開始": ""}])


def test_既定にだけ値が在る項目は会社に聞く():
    r = 集め.集める(_入力())
    assert 名 in r["会社に聞く"]
    assert 名 not in r["揃った"]
    assert 名 not in {x["鍵"] for x in r["事務所の既定へ"]}   # 事務所にはもう行が在る＝事務所へ聞き直さない
    assert r["ルールの下書き"] == []   # 既定を会社の決まりへ黙って写さない（答えが来るまで会社の欄は空）


def test_網の欠けに既定の値が載る():
    [行] = [x for x in 集め.網(_入力())["欠け"] if x["項目"] == 名]
    assert 行["段"] == "会社" and 行["既定"] == 既定
    [行] = [x for x in 集め.網(始める入力.入力())["欠け"] if x["項目"] == 名]
    assert "既定" not in 行   # 既定の行が無ければ載せない


def test_問いの1つ目の選択肢は既定の値で_答えはマスタの会社の欄へ():
    種 = [作り物.締めの文(s) for s in 集め.網の種(集め.網(_入力()), C) if s["何が無いか"] == 名]   # 問いの文は締めが書く
    m = 設問.まとめる(種, 会社=C, 支給月=月, 今日="2099-03-01", 既にある=[])
    assert not m["差し戻し"]
    [q] = m["問い"]
    頭, *残り = q["選択肢"]
    assert 頭["見出し"] == f"{集め.事務所の既定どおり}（{既定}）"
    assert 頭["振り分け"] and all(
        (f["対象"], f["反映先"], f["何を"], f["値"]) == ("会社", "マスタ/計算のルール", 名, 既定) for f in 頭["振り分け"])
    assert 既定 not in [x["見出し"] for x in 残り]   # 同じ値を 2 つの見出しで出さない
    assert 頁.問いの検査(m["問い"]) == []


def test_既定の行が無ければ選択肢に既定どおりを出さない():
    種 = [作り物.締めの文(s) for s in 集め.網の種(集め.網(始める入力.入力()), C) if s["何が無いか"] == 名]
    [q] = 設問.まとめる(種, 会社=C, 支給月=月, 今日="2099-03-01", 既にある=[])["問い"]
    assert not any(x["見出し"].startswith(集め.事務所の既定どおり) for x in q["選択肢"])


def test_設問は_md_を入力に取らない():
    for f in (設問.閉じる, 設問.まとめる):
        assert "md" not in inspect.signature(f).parameters, f.__name__
    assert not hasattr(設問, "_md_で決まる")


def test_毎月の書き戻しは_md_を読まない():
    for 道 in ("月次/答えの書き戻しを当てる.py",):
        木 = ast.parse((根 / 道).read_text(encoding="utf-8"))
        呼ぶ = {n.func.attr for n in ast.walk(木) if isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute)}
        assert not 呼ぶ & {"_md_を読む", "_md_の名"}, 道
        鍵 = {k.arg for n in ast.walk(木) if isinstance(n, ast.Call) for k in n.keywords}
        assert "md" not in 鍵, 道
