"""芯が読む会社の決まりの名（芯/設定の表.json）は、全部 項目の辞書（初期設定/項目.json）に在る。

辞書に無い名は、マスタの変更の記録の 項目 に書くと段の解決が「今の項目に無い名」と読んでその人を止める
（手当.通勤の限度を超えた分の行 が辞書に無かった）。辞書は 項目 と 社員の列（社員のタブの決まった列＝人.入社日 など）の 2 つで、
型の口.項目 がどちらも引く。辞書の外に置いてよいのは 芯/設定の表.json の 項目の外 に訳を書いた名（段の解決が作る鍵・まだマスタに
列が無い名）だけ。
"""
import importlib.util
import json
from pathlib import Path

import pytest

根 = Path(__file__).resolve().parents[2]
_spec = importlib.util.spec_from_file_location("初期設定_段の解決_芯が読む名", 根 / "初期設定" / "段の解決.py")
段 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(段)


def _表():
    return json.loads((根 / "芯" / "設定の表.json").read_text(encoding="utf-8"))["項目"]


def _辞書():
    d = json.loads((根 / "初期設定" / "項目.json").read_text(encoding="utf-8"))
    return {it["項目"] for it in d["項目"]} | {n for n in d["社員の列"] if not n.startswith("_")}


def 辞書に無い名(表: list[dict], 辞書: set[str]) -> list[str]:
    """芯が読むのに辞書に無く、訳も無い名。"""
    return sorted(e["名"] for e in 表 if e["名"] not in 辞書 and not e.get("項目の外"))


def test_芯が読む名は全部項目の辞書に在る():
    assert 辞書に無い名(_表(), _辞書()) == [], "芯/設定の表.json の名を 初期設定/項目.json に足す（足せない訳があれば 項目の外 に書く）"


def test_項目の外の訳の名は辞書に無い():
    """辞書に入った名の 項目の外 は消す（訳が古いまま残らない）。"""
    assert not {e["名"] for e in _表() if e.get("項目の外")} & _辞書()


def test_人ごとの支給控除の行の束は辞書に在る():
    """段の解決が人ごとの支給控除の 項目 として受ける名（人の行の束）も辞書に在る（変更の記録が名と読める）。"""
    assert set(段.人の行の束) <= _辞書()


@pytest.mark.parametrize("名", ["手当.通勤の限度を超えた分の行", "雇保.本人負担率", "社保.支援金を健保に含める", "人.入社日"])
def test_辞書に無い名を入れると赤(名):
    """注入: 辞書からその名を抜くと見つける（照らしが空回りしていない）。"""
    assert 辞書に無い名(_表(), _辞書() - {名}) == [名]


def test_訳の無い新しい名を表に足すと赤():
    assert 辞書に無い名(_表() + [{"名": "作り物.新しい決まり", "形": "字"}], _辞書()) == ["作り物.新しい決まり"]



def test_社員の列は項目として引ける():
    """社員のタブの決まった列は 型の口.項目 で芯の名でも列の名でも引け、段・仕事・書く先を持つ（設問が 人.入社日 で止まった）。
    社員の列の名（列 → 芯の名）と 書ける列 は同じ正本（項目.json の 社員の列）から出る。"""
    from 初期設定 import 型の口 as 口
    from 芯 import 設定
    名たち = set(口.社員の列たち())
    assert 名たち and set(設定.書ける列()) == 名たち and set(段.社員の列の名.values()) == 名たち
    for 名, it in 口.社員の列たち().items():
        for 引く名 in (名, it["列"]):
            x = 口.項目(引く名)
            assert x["項目"] == 名 and x["段"] == ["人"] and x["仕事"] in ("締める", "計算する")
            assert 口.項目の書く先(引く名) == ("2_マスタ/社員",)
