"""月の状態の構造・値・本番範囲を標準版更新で移す回帰。全て作り物の小さい行。"""
import importlib.util
import json
from pathlib import Path

import pytest

import drive口
from 初期設定 import 型の口
from 管理表 import 管理表 as 表
from 管理表 import 月の状態 as 状態
from 月次 import 月の根拠の保存 as 根拠の保存
from 道具.移し import 月の状態 as 移行
from 道具.移し import 月の表 as 旧月
import 作り物の顧客ID as 顧客


def _読む(名, path):
    spec = importlib.util.spec_from_file_location(名, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


版試験 = _読む("月状態移行の版試験", Path(__file__).resolve().parents[1] / "作り物" / "test_作り物_Driveの版.py")
当 = 版試験.当
今 = 版試験.今
月タブ, 会社タブ = 表.Driveのタブ(表.月の表), 表.Driveのタブ("会社")


def _事務所(*, 開始="209910", 月たち=("209908", "209910"), 旧列=True):
    d, root, sid = 版試験._事務所([[版試験.所["項目"], "v0.0.1", ""]])
    company = {"顧客ID": 顧客.自社, "会社": "作り物A", "組": "作り物の組", "状態": "毎月", "本番開始支給月": 開始}
    ch = 表.見出し("会社")
    d.物[sid]["タブ"][会社タブ] = [ch, [company.get(k, "") for k in ch]]
    h = (表.見出し(表.月の表)[:15] if 旧列 else 表.見出し(表.月の表)) + ["利用者のメモ"]
    rows = []
    for ym in 月たち:
        row = {"顧客ID": 顧客.自社, "会社": "作り物A", "組": "作り物の組", "支給年月": ym, "回": "月",
               **{s: "20991101" for s in 表.段たち}, "止まりの訳": "作り物の以前の記録", "利用者のメモ": "作り物の残すメモ"}
        rows.append([row.get(k, "") for k in h])
    d.物[sid]["タブ"][月タブ] = [h, *rows]
    return d, root, sid


def _回す(d, root, *, 当てる=True):
    return 当.main(["--根", root, "--Driveの版を書く", *(["--当てる"] if 当てる else [])], 口=d, 今=今)


def _月(d, sid):
    g = d.物[sid]["タブ"][月タブ]
    return [{k: row[i] if i < len(row) else "" for i, k in enumerate(g[0])} for row in g[1:]]


def _版(d, sid):
    return d.物[sid]["タブ"][版試験.既定のタブ][1][1]


def test_乾いた版更新は不足列だけ示し値も旧日付も変えない(capsys):
    d, root, sid = _事務所()
    before = json.dumps(d.物, ensure_ascii=False, sort_keys=True, default=repr)
    assert _回す(d, root, 当てる=False) == 0
    out = json.loads(capsys.readouterr().out)
    assert out["移行"]["残り"] and not out["完了"]
    assert json.dumps(d.物, ensure_ascii=False, sort_keys=True, default=repr) == before
    assert _版(d, sid) == "v0.0.1"


def test_標準更新は列追加から現状態と本番範囲まで終えて旧日付とメモと控えを残す(capsys):
    d, root, sid = _事務所()
    old = [list(r) for r in d.物[sid]["タブ"][月タブ]]
    assert _回す(d, root) == 0
    assert json.loads(capsys.readouterr().out)["完了"]
    rows = _月(d, sid)
    assert len(rows) == 1 and rows[0]["支給年月"] == "209910"
    row = rows[0]
    assert all(row[s] == "20991101" for s in 表.段たち)
    assert all(row[s] == "記録未確認" for s in 状態.工程たち)
    assert row["全体状況"] == "記録未確認"
    assert row["利用者のメモ"] == "作り物の残すメモ" and row["止まりの訳"] == "作り物の以前の記録"
    assert row["状態更新日時"] == "" and row["勤怠期間開始"] == "" and row["納品期限"] == ""
    assert _版(d, sid) == 型の口.形の版()
    backups = [x for x in d.物.values() if x["name"].startswith("控え_") and "タブ" in x]
    assert any(x["タブ"].get(月タブ) == old for x in backups)
    before = json.dumps(d.物, ensure_ascii=False, sort_keys=True, default=repr)
    assert _回す(d, root) == 0
    out = json.loads(capsys.readouterr().out)
    assert out["当てた"]["移行"]["回数"] == 0
    assert json.dumps(d.物, ensure_ascii=False, sort_keys=True, default=repr) == before


def test_空の本番開始月は推測せず以前の月も残す(capsys):
    d, root, sid = _事務所(開始="")
    assert _回す(d, root) == 0
    capsys.readouterr()
    assert [r["支給年月"] for r in _月(d, sid)] == ["209908", "209910"]


def test_状態を書いた応答が落ちても再開し完成済みの列と履歴を二重にしない(capsys):
    d, root, sid = _事務所(旧列=False)
    write = d.表へ書く
    failed = False

    def 書いてから落とす(file_id, area, values):
        nonlocal failed
        write(file_id, area, values)
        if file_id == sid and 月タブ in area and values == [["記録未確認"]] and not failed:
            failed = True
            raise RuntimeError("作り物の応答欠落")

    d.表へ書く = 書いてから落とす
    assert _回す(d, root) == 3
    capsys.readouterr()
    assert _版(d, sid) == "v0.0.1" and len(_月(d, sid)) == 2
    d.表へ書く = write
    assert _回す(d, root) == 0
    assert json.loads(capsys.readouterr().out)["完了"]
    assert len(_月(d, sid)) == 1
    assert all(_月(d, sid)[0][s] == "20991101" for s in 表.段たち)


@pytest.mark.parametrize("壊す", ["開始月", "現在状態", "根拠", "根拠の数", "重複"])
def test_意味を読めない既存値を変えず版も進めない(capsys, 壊す):
    d, root, sid = _事務所(旧列=False, 月たち=("209910",))
    g = d.物[sid]["タブ"][月タブ]
    if 壊す == "開始月":
        cg = d.物[sid]["タブ"][会社タブ]
        cg[1][cg[0].index("本番開始支給月")] = "209913"
    elif 壊す == "現在状態":
        g[1][g[0].index("最終納品")] = "作り物の意味が違う状態"
    elif 壊す == "根拠":
        g[1][g[0].index("進捗の根拠")] = "[1]"
    elif 壊す == "根拠の数":
        g[1][g[0].index("進捗の根拠")] = json.dumps({"工程": {"給与計算": {"対象": "不明"}}}, ensure_ascii=False)
    else:
        g.append(list(g[1]))
    before = [list(r) for r in g]
    assert _回す(d, root) == 3
    capsys.readouterr()
    assert _版(d, sid) == "v0.0.1" and d.物[sid]["タブ"][月タブ] == before


def test_本番開始前は旧管理表とフォルダの再点検でも月行を復活させない():
    d, root, sid = _事務所(旧列=False, 月たち=())
    companies = d.物[sid]["タブ"][会社タブ]
    old = {旧月.前のタブ["月"]: [["顧客ID", "支給月", "原本", "更新日"],
                                   [顧客.自社, "2099.08支給", "済", "20990831"]]}
    result = 旧月.組む(old, companies, 今の月の表=d.物[sid]["タブ"][月タブ])
    assert result["足す"] == [] and result["当てない"][0]["訳"] == "本番開始支給月より前（対象外）"
    folder = d.フォルダを作る(root, "作り物の月ごと")
    d.フォルダを作る(folder, "2099.08支給（8月分）")
    r = 当.点._結果()
    company = 表.会社の一覧を読む(companies)[顧客.自社]
    assert 当.点._月のフォルダを照らす(d, folder, company, r, {"2099.09支給"}) == []
    assert r.出す() == {}
    # 原本や月フォルダはそのまま残す。
    assert len(d.子を並べる(folder)) == 1


def test_移行の前値が変わった時は月行を削除せず人の変更を残す():
    d, root, sid = _事務所(旧列=False)
    result = 当.点._結果(当てる用=True)
    ctx = 当.点.部品の場(口=d, 根id=root, 物={型の口.Driveの名("管理表"): sid}, マスタの格子={}, 名から={}, 結果=result, 点=当.点)
    移行.照らす(ctx)
    plan = 当.計画を組む(d, result.出す())
    g = d.物[sid]["タブ"][月タブ]
    g[1][g[0].index("利用者のメモ")] = "作り物の並行変更"
    with pytest.raises(当.止める, match="点検の時と違う"):
        当.当てる(drive口.消しを開く(d, "道具/移しを当てる.py"), root, plan, 今=今)
    assert len(_月(d, sid)) == 2 and _月(d, sid)[0]["利用者のメモ"] == "作り物の並行変更"


def _根拠の参照を置く(d, root, sid):
    history = d.フォルダを作る(root, "作り物の会社の履歴")
    p = {"顧客ID": 顧客.自社, 型の口.名("履歴"): history}
    evidence = {"工程": {"給与計算": {"対象": 1, "完了": 1, "確認済み": True,
                                    "根拠": ["作り物の保存済み結果"], "完了の人の版": {"1": "作り物の版"}}}}
    cell = 根拠の保存.保存する(d, p, "209910", "月", evidence)
    g = d.物[sid]["タブ"][月タブ]
    g[1][g[0].index("進捗の根拠")] = cell
    # 参照は登録された会社の履歴からだけ読む。事務所の履歴の名前で推測しない。
    ph = 型の口.見出し("管理表", "置き場")
    pr = {"顧客ID": 顧客.自社, "会社": "作り物A", "組": "作り物の組", "物": 型の口.名("履歴"), "ID": history}
    d.物[sid]["タブ"][型の口.タブの名("管理表", "置き場")] = [ph, [pr.get(k, "") for k in ph]]
    return p, cell


def test_標準移行は短い参照も履歴の実物まで検証して受け入れ本文を増やさない(capsys):
    d, root, sid = _事務所(旧列=False, 月たち=("209910",))
    p, cell = _根拠の参照を置く(d, root, sid)
    assert 移行.組む(d.物[sid]["タブ"][月タブ], d.物[sid]["タブ"][会社タブ])["問う"] == []
    assert _回す(d, root) == 0
    assert json.loads(capsys.readouterr().out)["完了"]
    assert _月(d, sid)[0]["進捗の根拠"] == cell
    assert 根拠の保存.読む(d, p, _月(d, sid)[0])["工程"]["給与計算"]["完了"] == 1
    assert len([x for x in d.物.values() if x["name"].startswith("月の根拠_")]) == 1


@pytest.mark.parametrize("壊す", ["別月", "本文", "消失", "履歴登録"])
def test_標準移行は壊れた参照を初期値で上書きせず版を進めない(capsys, 壊す):
    d, root, sid = _事務所(旧列=False, 月たち=("209910",))
    p, cell = _根拠の参照を置く(d, root, sid)
    x = json.loads(cell)
    f = d.名で引く(p[型の口.名("履歴")], x["ファイル名"])
    if 壊す == "別月":
        x["支給年月"] = "209911"
        g = d.物[sid]["タブ"][月タブ]
        g[1][g[0].index("進捗の根拠")] = json.dumps(x, ensure_ascii=False)
    elif 壊す == "本文":
        d.ファイルを書き換える(f["id"], b"damaged")
    elif 壊す == "消失":
        del d.物[f["id"]]
    else:
        pg = d.物[sid]["タブ"][型の口.タブの名("管理表", "置き場")]
        pg.pop()
    before = [list(r) for r in d.物[sid]["タブ"][月タブ]]
    assert _回す(d, root) == 3
    capsys.readouterr()
    assert _版(d, sid) == "v0.0.1"
    assert d.物[sid]["タブ"][月タブ] == before
