"""Driveで呼ぶ 取り下げ: もう取り下げた問いを渡すと赤（exit 2・前は exit 0 で手順も赤も空）。入力の 訳の書き直し: true なら
1_問い の 取り下げ の列（J 列）だけを書き直す手順を返し、管理表の行は返さない。Drive は開かない（開く・足すを作り物に替える）。作り物のデータだけ。"""
from __future__ import annotations

import importlib.util
import io
import json
import sys
from pathlib import Path

import pytest

根 = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(根))
_s = importlib.util.spec_from_file_location("確認ページ_Driveで呼ぶ_書き直しの試験", 根 / "確認ページ" / "Driveで呼ぶ.py")
呼 = importlib.util.module_from_spec(_s)
_s.loader.exec_module(呼)
from 初期設定 import 質問と回答 as qa  # noqa: E402

頭 = qa.見出し("問い")
URL = "https://作り物/確認ページ/1"


def _格子():
    v = {"問いの鍵": "Q202702-01", "顧客ID": "C900", "聞いた支給月": "2027-02", "聞いた日": "2027-02-01", "問いの文": "作り物の問い",
         "確認ページへのリンク": URL, "取り下げ": "2027-02-01 要らなくなった：作り物の人の名が辞めた"}
    return {"1_問い": [頭, [v.get(c, "") for c in 頭]]}


@pytest.fixture
def 呼ぶ(monkeypatch, capsys):
    monkeypatch.setattr(呼.drive口, "開く", lambda **kw: object())
    monkeypatch.setattr(呼, "足す", lambda 口, 根id, 口名, 入力, 担当: {**入力, "格子たち": _格子()})

    def f(入力):
        monkeypatch.setattr(sys, "stdin", io.StringIO(json.dumps(入力, ensure_ascii=False)))
        code = 呼.main(["取り下げ", "--根", "作り物の根"])
        return code, json.loads(capsys.readouterr().out)
    return f


基 = {"顧客ID": "C900", "問いの鍵たち": ["Q202702-01"], "訳": "要らなくなった：E900 が辞めた（作り物）", "今日": "2027-02-10"}


def test_取り下げた問いを渡すと赤で書き直しの口を言う(呼ぶ):
    code, out = 呼ぶ(基)
    assert code == 2 and out["赤"] and "訳の書き直し" in out["赤"][0], out


def test_訳の書き直しならJ列だけを書く手順で管理表の行は無い(呼ぶ):
    code, out = 呼ぶ({**基, "訳の書き直し": True})
    assert code == 0, out
    assert [(x["タブ"], x["範囲"], x["値"]) for x in out["手順"] if x["する"] == "値を書く"] == [
        ("1_問い", "J2", [["2027-02-01 要らなくなった：E900 が辞めた（作り物）"]])]
    assert out["管理表の行"] == []
