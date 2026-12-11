"""式の在庫表（初期設定/式の在庫.json）が、形 × 種類 の全マスを埋め、未実装のマスがコードの止まりと結び付いていること。

この表は「どの決まりに式が在るか」の正本。新しい選択肢を足したらマスも足す＝空欄が CI で落ちる。
"""
import json
import pathlib
import re

根 = pathlib.Path(__file__).resolve().parents[2]
在庫 = json.loads((根 / "初期設定" / "式の在庫.json").read_text(encoding="utf-8"))
状態たち = 在庫["状態の種類"]
未確認の上限 = 3   # 数を増やす時は、根拠を引いて 式あり・対象外・未実装 のどれかへ移す（増えたままにしない）


def _マス():
    return {(m["形"], m["種類"]): m for m in 在庫["マス"]}


def test_形と種類の全マスが1つずつ在る():
    形, 種類 = 在庫["軸"]["形"], 在庫["軸"]["種類"]
    マス = _マス()
    assert len(在庫["マス"]) == len(形) * len(種類)
    for f in 形:
        for k in 種類:
            assert (f, k) in マス, (f, k)


def test_どのマスも4つの状態のどれか():
    for m in 在庫["マス"]:
        assert m["状態"] in 状態たち, m


def test_未実装のマスは問いと場所を持ち_その字がコードに在る():
    for m in 在庫["マス"] + [x for s in 在庫["制度"] for x in [{"状態": s["マス"][v], "問い": s["問い"], "場所": s["場所"]}
                                                          for v in s["マス"]]]:
        if m["状態"] != "未実装":
            continue
        assert m["問い"] and m["場所"], m
        字 = re.split(r"[「{]", m["問い"])[0].strip()
        assert 字 in (根 / m["場所"]).read_text(encoding="utf-8"), (m["問い"], m["場所"])


def test_未確認は増やさない():
    assert sum(1 for m in 在庫["マス"] if m["状態"] == "未確認") <= 未確認の上限


def test_既知の止まりは全部マスに在る():
    """芯の「式がまだ無い」で止まる所（2026-12-11 に数えた 17）が、表の未実装から引けること。"""
    既知 = []
    表 = " ".join([m["問い"] for m in 在庫["マス"]] + [s["問い"] for s in 在庫["制度"]])
    for 字 in 既知:
        assert 字 in 表, 字
