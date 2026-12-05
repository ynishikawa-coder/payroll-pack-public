"""業務の結果保存と管理表更新を分け、給与の再計算なしで再開する。値は全て作り物。"""
import json

import pytest

import test_出す as 元
from 月次 import 月の表 as 月
from 月次 import 月の根拠 as 根拠
from 管理表 import 管理表 as 表


def _登録(d, p):
    return 表.行の辞書("出した物", d.表を読む(p["管理表"], f"'{表.Driveのタブ('出した物')}'!A1:ZZ"))


@pytest.mark.parametrize("error", [OSError, KeyboardInterrupt])
def test_成果物保存後の管理表エラーは未完了を返し同期だけで回復する(monkeypatch, error):
    d, p = 元.置き場を作る()
    元.移せる(d)
    calls = []
    run = 元.回す口()

    def 回す(*a, **k):
        calls.append("計算")
        return run(*a, **k)

    apply = 月._当てる
    monkeypatch.setattr(月, "_当てる", lambda *a, **k: (_ for _ in ()).throw(error("作り物の管理表障害")))
    code, out = 元.出す.出す(d, p, "2099-01", "給与", 回す=回す)
    assert code == 2 and out["出した"] and out["結果保存"] == "完了"
    assert out["管理表更新"] == "未完了" and not out["全体完了"]
    assert "月次/月の表.py 同期" in out["再開"] and out["保存した根拠"]["出した物"]
    saved = set(d.物)
    monkeypatch.setattr(月, "_当てる", apply)
    assert 月.状態を更新する(d, p, "209901", "月")["管理表更新完了"]
    assert calls == ["計算"] and set(d.物) == saved
    assert {r["今の版"] for r in _登録(d, p)} == {r["名"] for r in out["置いた"]}
    row = 元.月の表を読む(d, p)
    assert row["最終納品"] != "完了" and row[表.段たち[-1]] == ""


def test_再開記録の保存も失敗したら元の入力版を含む根拠と専用再開を返す(monkeypatch):
    d, p = 元.置き場を作る(前の版=True)
    元.移せる(d)
    monkeypatch.setattr(月, "_記録を置く", lambda *a, **k: (_ for _ in ()).throw(OSError("作り物の履歴障害")))
    code, out = 元.出す.出す(d, p, "2099-01", "給与", 回す=元.回す口())
    assert code == 2 and out["結果保存"] == "一部完了" and not out["全体完了"]
    assert out["再開記録"] == "" and "--保存した根拠" in out["再開"]
    facts = out["保存した根拠"]
    assert facts["工程"]["給与計算"]["保存済み"]
    assert len(facts["出した物"]) == 1 and len(facts["必要な成果物"]) == 2
    assert all("人の版" in x and "成果物の人の版" in x and "成果物の版" in x for x in facts["出した物"])
    actual = {x["name"] for x in d.子を並べる(p["2_出す物"])}
    assert {x["名"] for x in facts["出した物"]} < actual
    assert {x["名"] for x in out["履歴移動を確認する物"]} == actual - {x["名"] for x in facts["出した物"]}
    assert {x["名"] for x in facts["旧版の整理"]} == {x["名"] for x in out["履歴移動を確認する物"]}
    assert "旧版の履歴移動" in out["残作業"] and "9_履歴" in out["旧版の残作業"]
    assert not _登録(d, p)
    assert not [x for x in d.子を並べる(p["9_履歴"]) if x["name"].startswith("月の状態_")]
    json.dumps(facts, ensure_ascii=False)


def test_二個目まで保存して記録だけ止まったら最初の記録で全件保存済みと扱わない(monkeypatch):
    d, p = 元.置き場を作る()
    元.移せる(d)
    record = 月._記録を置く

    def 二個目の記録を止める(口, place, ym, kind, facts, change, failure):
        if len((facts or {}).get("出した物") or []) > 1:
            raise OSError("作り物の二個目の記録障害")
        return record(口, place, ym, kind, facts, change, failure)

    monkeypatch.setattr(月, "_記録を置く", 二個目の記録を止める)
    code, out = 元.出す.出す(d, p, "2099-01", "給与", 回す=元.回す口())
    assert code == 2 and out["結果保存"] == "完了" and out["成果物照合"] == "完了", out
    assert out["管理表更新"] == "未完了" and not out["再開記録"]
    assert "--保存した根拠" in out["再開"] and len(out["保存した根拠"]["出した物"]) == 2
    assert len([x for x in d.子を並べる(p["9_履歴"]) if x["name"].startswith("月の状態_")]) == 1
    saved = {f["id"] for f in d.子を並べる(p["2_出す物"])}
    monkeypatch.setattr(月, "_記録を置く", record)
    facts = 月.保存した根拠を照らす(d, p, "209901", "月", out)
    assert 月.状態を更新する(d, p, "209901", "月", 事実=facts)["管理表更新完了"]
    assert len(_登録(d, p)) == 2 and {f["id"] for f in d.子を並べる(p["2_出す物"])} == saved


@pytest.mark.parametrize("error", [OSError, KeyboardInterrupt])
def test_成果物の値保存後の応答欠落は取得済みのIDと予定内容で保存物を回収する(monkeypatch, error):
    d, p = 元.置き場を作る()
    元.移せる(d)
    write = d.表へまとめて書く

    def 保存して応答だけ落とす(fid, 書く, **k):
        result = write(fid, 書く, **k)
        if d.物[fid]["親"] == p["2_出す物"]:
            raise error("作り物の成果物の応答欠落")
        return result

    monkeypatch.setattr(d, "表へまとめて書く", 保存して応答だけ落とす)
    code, out = 元.出す.出す(d, p, "2099-01", "給与", 回す=元.回す口())
    assert code == 2 and out["結果保存"] == "一部完了" and out["成果物照合"] == "完了", out
    assert out["残った物"][0]["中身"] == "書けた" and len(out["保存した根拠"]["出した物"]) == 1
    assert len(_登録(d, p)) == 1 and len(out["未保存または未確認の物"]) == 1
    facts = 月.保存した根拠を照らす(d, p, "209901", "月", out)
    saved = {f["id"] for f in d.子を並べる(p["2_出す物"])}
    assert 月.状態を更新する(d, p, "209901", "月", 事実=facts)["管理表更新完了"]
    assert {f["id"] for f in d.子を並べる(p["2_出す物"])} == saved


def test_計算中断も月の残件に記録する():
    d, p = 元.置き場を作る()

    def 中断(*a, **k):
        raise KeyboardInterrupt("作り物の中断")

    code, out = 元.出す.出す(d, p, "2099-01", "給与", 回す=中断)
    assert code == 2 and not out["出した"] and out["管理表に残した"]
    assert "KeyboardInterrupt" in 元.月の表を読む(d, p)["残件"]
    assert not d.子を並べる(p["2_出す物"])


def test_成果物の読戻しだけ落ちても元の予定内容と照合して同期だけ再開できる(monkeypatch):
    d, p = 元.置き場を作る()
    元.移せる(d)
    fingerprint = 根拠.原本の指紋
    monkeypatch.setattr(根拠, "原本の指紋", lambda *a, **k: (_ for _ in ()).throw(OSError("作り物の読戻し障害")))
    code, out = 元.出す.出す(d, p, "2099-01", "給与", 回す=元.回す口())
    assert code == 2 and out["結果保存"] == "一部完了" and out["成果物照合"] == "未完了"
    assert not out["再開記録"] and "--保存した根拠" in out["再開"]
    assert all(len(x["保存した内容の版"]) == 64 for x in out["保存した根拠"]["出した物"])
    monkeypatch.setattr(根拠, "原本の指紋", fingerprint)
    facts = 月.保存した根拠を照らす(d, p, "209901", "月", out)
    files = {f["id"] for f in d.子を並べる(p["2_出す物"])}
    assert 月.状態を更新する(d, p, "209901", "月", 事実=facts)["管理表更新完了"]
    assert {f["id"] for f in d.子を並べる(p["2_出す物"])} == files
    # 保存後に誰かが実物を変えたら、同じ名前とURLでも古い証拠の再利用を拒む。
    sheet = next(f for f in d.子を並べる(p["2_出す物"]) if f["name"].startswith("取り込み"))
    d.表へ書く(sheet["id"], "'取り込み'!A2", [["作り物の変更後"]])
    with pytest.raises(表.拒む, match="内容が実物と一致しない"):
        月.保存した根拠を照らす(d, p, "209901", "月", out)


def test_保存した内容が予定と違えば結果保存を完了と報告しない(monkeypatch):
    d, p = 元.置き場を作る()
    元.移せる(d)
    monkeypatch.setattr(根拠, "原本の指紋", lambda *a, **k: "a" * 64)
    code, out = 元.出す.出す(d, p, "2099-01", "給与", 回す=元.回す口())
    assert code == 2 and not out["出した"] and out["結果保存"] == "不一致"
    assert not out["全体完了"] and "保存した根拠" in out
    assert not _登録(d, p)
