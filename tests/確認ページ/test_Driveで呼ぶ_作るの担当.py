"""Driveで呼ぶ 作る: 担当の組の窓には、ほかの組の 顧客ID について何も答えない（会社の名を引く前に担当で断る）。作り物のデータだけ。"""
from __future__ import annotations

import importlib.util
from pathlib import Path

import pytest

根 = Path(__file__).resolve().parents[2]
_s = importlib.util.spec_from_file_location("確認ページ_Driveで呼ぶ_試験", 根 / "確認ページ" / "Driveで呼ぶ.py")
呼 = importlib.util.module_from_spec(_s)
_s.loader.exec_module(呼)

会社の格子 = [["顧客ID", "会社", "組", "担当", "状態"],
           ["9001", "作り物の会社A", "作り物の組", "", ""],
           ["9002", "作り物の会社B", "ほかの作り物の組", "", ""]]


class _口:
    def タブを並べる(self, sid):
        return ["1_問い"]


@pytest.fixture
def 足す(monkeypatch):
    monkeypatch.setattr(呼.置, "事務所の物", lambda 口, 根id: {呼.問答.ファイル(): "作り物のsid"})
    monkeypatch.setattr(呼.drive口, "まとめて読む", lambda 口, sid, 範囲たち: [[] for _ in 範囲たち])
    monkeypatch.setattr(呼, "_会社の格子", lambda 口, 物: 会社の格子)
    return lambda 入力, 担当=None: 呼.足す(_口(), "作り物の根", "作る", 入力, 担当)


@pytest.mark.parametrize("顧客ID", ["9002", "9999"])
def test_担当の窓はほかの組と無い顧客IDを同じに断る(足す, 顧客ID):
    """ほかの組の 顧客ID も、管理表に無い 顧客ID も、同じ _断る（exit 3）＝在るかどうかを担当の窓へ漏らさない。"""
    with pytest.raises(呼._断る):
        足す({"組": "作り物の組", "顧客ID": 顧客ID}, 担当="作り物の組")


def test_担当の組の顧客IDなら会社の名を管理表から入れる(足す):
    入力 = 足す({"組": "作り物の組", "顧客ID": "9001"}, 担当="作り物の組")
    assert 入力["会社"] == "作り物の会社A"
    assert 入力["組の会社たち"] == ["作り物の会社A"]   # 名の会社の字を会社へ結ぶ並び（ほかの組の会社は入れない）
    assert "表" in 入力
