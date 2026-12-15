"""給与の値: 書き方の表（芯/設定の表.json の 書き方）と検品の字の段（芯/検品.py）が食い違うと、LLM が見本どおり書いた値が
不合格のまま直せず止まり続けるか、落ちる例（12,000・7.5・全角の数字など）が合格して計算に入る。
作り物のマスタは使わない: 見本と落ちる例は表の正本の字で、それをその形の実の項目 1 つずつに当てる。"""
from __future__ import annotations

import json

import pytest

from 月次 import 検品
from 芯 import 設定
from 芯 import 検品 as 芯の検品


def _形ごとの項目():
    out = {}
    for 名, e in 設定.表().items():
        if 名 in 設定.段の直し("日のそろえ"):   # 日の項目は形（数）の見本と違う字（1〜28 か 末）
            continue
        形 = 設定._書き方の形(e)
        if 形 not in out or (e.get("範囲") and not 設定.表()[out[形]].get("範囲")):   # 範囲を持つ項目を先に（落ちる例に範囲で落ちる字がある）
            out[形] = 名
    return out


_項目 = _形ごとの項目()
_形たち = sorted(f for f in 芯の検品._形の字 if f in _項目)


def test_字で見る形は全部が項目を持つ():
    assert _形たち, "字で見る形を持つ項目が 1 つも無い"


@pytest.mark.parametrize("形", _形たち)
def test_見本は合格し落ちる例は不合格(形):
    名 = _項目[形]
    w = 設定.書き方(名)
    r = 検品.セルの検品(名, w["見本"])
    assert r is None or r[0] != 芯の検品.字の段, f"{形}（{名}）の見本 {w['見本']} が字の段で落ちた: {r}"
    for x in w["落ちる例"]:
        assert 検品.セルの検品(名, x) is not None, f"{形}（{名}）の落ちる例 {x} が合格した"


@pytest.mark.parametrize("名", sorted(設定.曜日ごとに置ける項目()))
def test_曜日ごとの値は曜日ごとに形の見本で合格し全角は不合格(名):
    # 曜日で所定が違う人の値（{曜日: 値}）を字の段で落とすと、LLM が 1 つの値に直して所定と残業の数えが変わる
    見本 = {"時間": "8:00", "時刻": "9:00"}[設定.書き方(名)["形"]]   # 形の見本（161:22）は 1 日の範囲の外
    assert 検品.セルの検品(名, json.dumps({"月": 見本, "土": ""}, ensure_ascii=False)) is None
    assert 検品.セルの検品(名, json.dumps({"月": "８:00"}, ensure_ascii=False)) is not None
    assert 検品.セルの検品(名, json.dumps({"Mon": 見本})) is not None


@pytest.mark.parametrize("列", ["適用開始", "対象", "段"])
def test_行のIDの見本は合格し落ちる例は不合格(列):
    # 行の ID（適用開始・対象・段）が 2026-04 や 全社 のまま通ると、その行は段の解決で効く版・段に当たらず値が黙って外れる
    w = 設定.行のIDの書き方(列)
    assert 検品._IDの字の訳(列, w["見本"]) == "", f"{列} の見本 {w['見本']} が落ちた"
    for x in w["落ちる例"]:
        if x == "改行を含む字":   # 表の落ちる例は字の説明（改行そのものは JSON の見本に置かない）
            x = "00\n12"
        assert 検品._IDの字の訳(列, x) != "", f"{列} の落ちる例 {x!r} が合格した"
