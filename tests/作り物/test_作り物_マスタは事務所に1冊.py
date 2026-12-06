"""再現（台帳 3A-7・3B-6・3C-5）: マスタは事務所の根に 1 冊（木.事務所の物）。

- 3A-7: 始める が組ごとに 2_マスタ（置き場・シート）を起こしていた。
- 3B-6: 会社によってマスタの名が 2_マスタ と マスタ に分かれた（組ごとに起こした物と事務所の 1 冊）。
- 3C-5: 型の 置き場の物 に マスタ が残り、置き場タブに 物＝2_マスタ の行を書けた。
置き場に マスタ の行が在れば、何の行かを言って止める（事務所の根の 1 冊は置き場に登録しない＝行を消す）。作り物の値だけ。"""
import importlib.util
import sys
from pathlib import Path

import pytest

import 始める入力の作り物 as 始める入力

根 = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(根))
import 管理表.管理表 as 管理表  # noqa: E402
import 作り物の顧客ID as 顧客  # noqa: E402

_spec = importlib.util.spec_from_file_location("初期設定_始める_マスタ", 根 / "初期設定" / "始める.py")
始める = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(始める)
型の口 = 管理表.型の口
マスタの名たち = {型の口.名("マスタ"), 型の口.Driveの名("マスタ")}


def test_3A_7_始めるは組ごとにマスタを起こさない():
    r = 始める入力.締めて(始める.始める)(始める入力.入力())
    assert not [x for x in r["置き場"] if x.rsplit("/", 1)[-1] in マスタの名たち], r["置き場"]
    assert not (set(r["シート"]) & マスタの名たち), sorted(r["シート"])


def test_3A_7_マスタは事務所の物():
    assert "マスタ" in 型の口.木()["事務所の物"]
    assert "マスタ" not in 型の口.木()["会社の根の物"]


@pytest.mark.parametrize("名", sorted(マスタの名たち))
def test_3C_5_置き場の物にマスタは無い(名):
    assert 名 not in 型の口.置き場の物()
    assert not 型の口.置き場の物の名か(名)


@pytest.mark.parametrize("名", sorted(マスタの名たち))
def test_3B_6_置き場のマスタの行は事務所に1冊と言って止める(名):
    一覧 = [["顧客ID", "会社", "組", "担当", "状態"], [顧客.甲, "作り物A", "組X", "", ""]]
    表 = [["顧客ID", "会社", "組", "物", "ID"], [顧客.甲, "作り物A", "組X", "会社の根", "id-根-X"],
         [顧客.甲, "作り物A", "組X", 名, "id-マスタ-X"]]
    r = 管理表.置き場の登録を移す({"置き場": 表, "会社の一覧": 一覧, "台帳": {}})
    assert r["手順"] == [] and len(r["問い"]) == 1
    assert "事務所の根に 1 冊" in r["問い"][0]["訳"] and "行を消す" in r["問い"][0]["訳"]
    赤 = 型の口.置き場の登録の赤(表, 一覧)
    assert [r.訳 for r in 赤 if "事務所の根に 1 冊" in r.訳], 赤
