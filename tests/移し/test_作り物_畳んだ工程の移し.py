"""#785 で畳んだ工程（給与ソフトとの照合）を持つ保存済みの進捗の根拠を、移しを当てる 1 本の道で今の型へ移す回帰。
全て作り物の小さい値。本番の 9_履歴 の根拠と同じ形（参照のセル＋履歴の本文）を作り物の値で組む。"""
import importlib.util
import json
from pathlib import Path

import pytest

from 初期設定 import 型の口
from 管理表 import 月の状態 as 状態
from 月次 import 月の根拠の保存 as 根拠の保存
from 道具.移し import 月の状態 as 移行
import 作り物の顧客ID as 顧客


def _読む(名, path):
    spec = importlib.util.spec_from_file_location(名, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


元 = _読む("畳んだ工程の移しの元", Path(__file__).resolve().parent / "test_作り物_月の状態の移し.py")
_事務所, _回す, _月, _版, 月タブ, 会社タブ = 元._事務所, 元._回す, 元._月, 元._版, 元.月タブ, 元.会社タブ

# 今の型の 9 工程と、#785 で畳んだ 1 工程。今まで在った工程の名は全部ここに並べる（畳む時に移しが要る印）。
歴代の工程 = (
    "原本受領", "原本読取・台帳取込", "確認事項の送付", "回答・設定反映", "勤怠集計・確定",
    "給与計算", "成果物作成", "給与ソフト取込", "給与ソフトとの照合", "最終納品",
)
照合 = "給与ソフトとの照合"


def _旧い証拠():
    # 9_履歴 に残る形: 工程ごとに 対象・完了・確認済み・根拠・完了の人の版。照合の段が入っている。
    def 段(n, 物="作り物の保存済み結果"):
        return {"対象": n, "完了": n, "確認済み": True, "根拠": [物], "完了の人の版": {str(i): "作り物の版" for i in range(1, n + 1)}}
    return {"工程": {"給与計算": 段(2), "給与ソフト取込": 段(1), 照合: 段(2, "作り物の照合の記録")}}


def _履歴(d, root, sid):
    history = d.フォルダを作る(root, "作り物の会社の履歴")
    ph = 型の口.見出し("管理表", "置き場")
    pr = {"顧客ID": 顧客.自社, "会社": "作り物A", "組": "作り物の組", "物": 型の口.名("履歴"), "ID": history}
    d.物[sid]["タブ"][型の口.タブの名("管理表", "置き場")] = [ph, [pr.get(k, "") for k in ph]]
    return history, {"顧客ID": 顧客.自社, 型の口.名("履歴"): history}


def _旧い参照を置く(d, root, sid):
    """保存する は今の型でしか書かないので、#785 より前に保存された本文と同じ bytes を本文を組むで作って置く。"""
    history, p = _履歴(d, root, sid)
    key = {"顧客ID": 顧客.自社, "支給年月": "209910", "回": "月"}
    raw, digest, 名 = 根拠の保存.本文を組む(key, _旧い証拠())
    fid = d.ファイルを置く(history, 名, raw, "application/json")
    ref = {"形式": 根拠の保存.参照の形式, "版": 根拠の保存.版, **key, "sha256": digest, "バイト数": len(raw),
           "ファイル名": 名, "参照": d.リンク(fid), "状態更新日時": "2099-11-01T09:00:00+09:00"}
    cell = json.dumps(ref, ensure_ascii=False)
    g = d.物[sid]["タブ"][月タブ]
    g[1][g[0].index("進捗の根拠")] = cell
    return p, cell, fid


def _根拠のファイル(d):
    return [x for x in d.物.values() if x["name"].startswith("月の根拠_")]


def test_畳んだ工程を持つ保存済みの参照は読めず_移しの後は読めて照合の記録も残る(capsys):
    d, root, sid = _事務所(旧列=False, 月たち=("209910",))
    p, cell, old = _旧い参照を置く(d, root, sid)
    with pytest.raises(根拠の保存.根拠の保存の誤り):
        根拠の保存.読む(d, p, _月(d, sid)[0])
    assert _回す(d, root) == 0
    out = json.loads(capsys.readouterr().out)
    assert out["完了"]
    assert _版(d, sid) == 型の口.形の版()
    row = _月(d, sid)[0]
    assert row["進捗の根拠"] != cell
    e = 根拠の保存.読む(d, p, row)
    assert 照合 not in e["工程"] and e["工程"]["給与計算"]["完了"] == 2 and e["工程"]["給与ソフト取込"]["完了"] == 1
    assert e["畳んだ工程"][照合]["根拠"] == ["作り物の照合の記録"]
    assert e["状態更新日時"] == "2099-11-01T09:00:00+09:00"
    # 元の本文は消さず残す（新しい本文は別の名で置く）。
    assert old in d.物 and len(_根拠のファイル(d)) == 2
    状態.評価する(e)
    # 2 回目は何も当てない（冪等）。
    before = json.dumps(d.物, ensure_ascii=False, sort_keys=True, default=repr)
    assert _回す(d, root) == 0
    assert json.loads(capsys.readouterr().out)["当てた"]["移行"]["回数"] == 0
    assert json.dumps(d.物, ensure_ascii=False, sort_keys=True, default=repr) == before


def test_乾いた回しは畳んだ工程を問いにせず_根拠もidも出さず何も書かない(capsys):
    d0, root0, _ = _事務所(旧列=False, 月たち=("209910",))
    assert _回す(d0, root0, 当てる=False) == 0
    答え待ちの元 = json.loads(capsys.readouterr().out)["移行"]["答え待ち"]  # 作り物の事務所が元から持つ分
    d, root, sid = _事務所(旧列=False, 月たち=("209910",))
    p, cell, old = _旧い参照を置く(d, root, sid)
    before = json.dumps(d.物, ensure_ascii=False, sort_keys=True, default=repr)
    assert _回す(d, root, 当てる=False) == 0
    text = capsys.readouterr().out
    out = json.loads(text)
    # 乾いた回しの 完了 は当てる時だけ立つ。乾いた回しで示せるのは、移しが問いを 1 つも残さない事。
    assert sum(c["数"]["問う物"] for c in out["移行"]["最初の案"].values()) == 0
    assert out["移行"]["答え待ち"] == 答え待ちの元
    assert out["移行"]["最初の案"][顧客.自社]["数"]["書く"] == 1
    assert any("畳んだ工程を持つ進捗の根拠" in x for x in out["移行"]["残り"])
    assert json.dumps(d.物, ensure_ascii=False, sort_keys=True, default=repr) == before
    for 出さない in (old, root, sid, "作り物の照合の記録", "作り物の保存済み結果", json.loads(cell)["sha256"]):
        assert 出さない not in text


def test_inline_の根拠に残る畳んだ工程も移す(capsys):
    d, root, sid = _事務所(旧列=False, 月たち=("209910",))
    g = d.物[sid]["タブ"][月タブ]
    g[1][g[0].index("進捗の根拠")] = json.dumps(_旧い証拠(), ensure_ascii=False)
    assert _回す(d, root) == 0
    assert json.loads(capsys.readouterr().out)["完了"]
    e = 根拠の保存.読む(None, None, _月(d, sid)[0])
    assert 照合 not in e["工程"] and e["畳んだ工程"][照合]["完了"] == 2


def test_新しい本文を置いた後に落ちても同じ命令で再開し本文を二重にしない(capsys):
    d, root, sid = _事務所(旧列=False, 月たち=("209910",))
    p, cell, old = _旧い参照を置く(d, root, sid)
    write = d.表へ書く
    failed = False

    def 落とす(file_id, area, values):
        nonlocal failed
        if file_id == sid and 月タブ in area and not failed and any("月の進捗の根拠参照" in str(v) for v in values):
            failed = True
            raise RuntimeError("作り物の応答欠落")
        return write(file_id, area, values)

    d.表へ書く = 落とす
    assert _回す(d, root) == 3
    capsys.readouterr()
    assert failed and _版(d, sid) == "v0.0.1" and _月(d, sid)[0]["進捗の根拠"] == cell
    d.表へ書く = write
    assert _回す(d, root) == 0
    assert json.loads(capsys.readouterr().out)["完了"]
    assert len(_根拠のファイル(d)) == 2
    assert 照合 not in 根拠の保存.読む(d, p, _月(d, sid)[0])["工程"]


def test_畳んだ工程の外の壊れは今まで通り問いで止め版を進めない(capsys):
    d, root, sid = _事務所(旧列=False, 月たち=("209910",))
    p, cell, old = _旧い参照を置く(d, root, sid)
    d.ファイルを書き換える(old, b"damaged")
    before = [list(r) for r in d.物[sid]["タブ"][月タブ]]
    assert _回す(d, root) == 3
    capsys.readouterr()
    assert _版(d, sid) == "v0.0.1" and d.物[sid]["タブ"][月タブ] == before


def test_知らない工程は畳んだ工程でないので問いのまま(capsys):
    d, root, sid = _事務所(旧列=False, 月たち=("209910",))
    e = _旧い証拠()
    e["工程"]["作り物の知らない工程"] = e["工程"].pop(照合)
    g = d.物[sid]["タブ"][月タブ]
    g[1][g[0].index("進捗の根拠")] = json.dumps(e, ensure_ascii=False)
    assert _回す(d, root) == 3
    capsys.readouterr()
    assert _版(d, sid) == "v0.0.1"


def test_工程を畳む時は移しに名を足さないと落ちる():
    """守りの形: 今まで在った工程は 今の工程 か 移しが知る畳んだ工程 のどちらかに必ず入る。"""
    assert set(歴代の工程) <= set(状態.工程たち) | set(移行.畳んだ工程)
    assert set(状態.工程たち) <= set(歴代の工程), "工程を足した時は 歴代の工程 にも足す"
    assert not set(移行.畳んだ工程) & set(状態.工程たち)
    for 名 in 移行.畳んだ工程:
        e = {"工程": {名: {"対象": 1, "完了": 1, "確認済み": True, "根拠": ["作り物"], "完了の人の版": {"1": "作り物"}}}}
        assert 名 not in 移行.畳む(e)["工程"]
