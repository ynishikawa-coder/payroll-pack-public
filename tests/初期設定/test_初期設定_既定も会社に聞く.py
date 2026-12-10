"""事務所の既定に頼る項目も会社への問いに（2026-12-04 オーナー）。作り物の値だけ。

決まり:
- 会社の決まりの正本はマスタ 1 つ。事務所の既定に値が在る項目も、会社の欄が空なら会社への問いにする。
- 欠けの行に事務所の既定の値を載せる（選択肢の文は LLM が書く）。
- 会社の決まりの md は読まない（設問・毎月の答えの書き戻しのどれも md を入力に取らない）。
"""
import importlib.util
import inspect
import sys
from pathlib import Path

根 = Path(__file__).resolve().parents[2]
if str(根) not in sys.path:
    sys.path.insert(0, str(根))

import 始める入力の作り物 as 始める入力  # noqa: E402
from 初期設定 import 設問  # noqa: E402


def _読む(名, 道):
    s = importlib.util.spec_from_file_location(名, 道)
    m = importlib.util.module_from_spec(s)
    s.loader.exec_module(m)
    return m


集め = _読む("初期設定_決まりを集める_既定も聞く", 根 / "初期設定" / "決まりを集める.py")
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


def test_設問は_md_を入力に取らない():
    for f in (設問.閉じる, 設問.まとめる):
        assert "md" not in inspect.signature(f).parameters, f.__name__
    assert not hasattr(設問, "_md_で決まる")
