"""網（初期設定/決まりを集める.網の名）が前もって問う名は、読み手の正本（芯/設定.前もって聞く名か）だけで決まる。

壊れても気づかない所: 項目.json に会社に聞く項目を足して読み手の正本（芯の表か 芯の外で読む名の形）に置き忘れると、
本番の網が その会社の全部の問いを出す前に止まる。逆に、空が答えの名・読んだ人だけを止める名を前もって問うと、
使わない会社にまで問いの種を出して差し戻しになる（本番の締めで 皆勤の条件・時間給の丸め・日割の割る数 が出た）。
"""
import importlib.util
import json
from pathlib import Path

根 = Path(__file__).resolve().parents[2]
_spec = importlib.util.spec_from_file_location("初期設定_決まりを集める_網の正本", 根 / "初期設定" / "決まりを集める.py")
集 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(集)
設定 = 集._芯の設定


def _項目():
    return json.loads((根 / "初期設定" / "項目.json").read_text(encoding="utf-8"))


def test_網に掛かりうる名は全部読み手の正本に在る():
    """網の名 が止まらずに作れる＝会社に聞く・事務所の既定の項目は、みな芯の表か 芯の外で読む名の形 に在る。"""
    名たち = [e["名"] for e in 集.網の名()]
    assert 名たち and len(名たち) == len(set(名たち))


def test_網は前もって聞く名だけを問う():
    for e in 集.網の名():
        assert 設定.前もって聞く名か(e["名"]), e["名"]


def test_空が答えの名と読んだ人を止める名は網に掛からない():
    """芯の外の名で 空の時 が 前もって聞く でない物（休日.人の休日 の空＝人の休日は無い など）は前もって問わない。"""
    網 = {e["名"] for e in 集.網の名()}
    外 = 設定.芯の外の形()
    assert not {n for n, e in 外.items() if e["空の時"] != "前もって聞く"} & 網


def test_読んだ人だけを止める芯の名は網に掛からない():
    """皆勤の条件・時間給の丸め・日割の割る数 は、その月にその値を読んで止まった人から問う（使わない会社に問わない）。"""
    網 = {e["名"] for e in 集.網の名()}
    for 名 in ("手当.皆勤の条件", "端数.時間給の丸め", "日割.割る数"):
        if 名 in 設定.表():
            assert 名 not in 網, 名


def test_畳んだ名は項目にも芯の外の表にも無い():
    d = _項目()
    畳んだ = {n for n in d.get("畳んだ名", {}) if n != "説明"}
    assert 畳んだ
    assert not 畳んだ & {it["項目"] for it in d["項目"]}
    assert not 畳んだ & set(設定.芯の外の形()) and not 畳んだ & set(設定.表())


def test_読み手の正本に無い名は止める():
    """注入: どちらの表にも無い名を問うと黙って外さずに止める。"""
    import pytest
    with pytest.raises(ValueError):
        設定.前もって聞く名か("作り物.誰も読まない名")
