"""回帰の見張り: 移し終えた前の形のタブを、控えを 9_履歴 に置いてから消す 1 命令（道具/古いタブを消す.py）。
値は全部作り物（顧客ID は X001…・id は作り物の口が振る字）。本番へは書かない。"""
import importlib.util
import json
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

import pytest

import drive口
from drive口.作り物 import 作り物のDrive
from 初期設定 import 型の口
from 管理表 import 管理表 as 表
from 道具.移し import _新しい形 as 形
from 作り物のDriveの版 import 版を置く  # noqa: E402

根 = Path(__file__).resolve().parents[2]
_s = importlib.util.spec_from_file_location("古いタブを消す", 根 / "道具" / "古いタブを消す.py")
消 = importlib.util.module_from_spec(_s)
_s.loader.exec_module(消)
今 = datetime(2099, 11, 30, 22, 0, 5, tzinfo=ZoneInfo("Asia/Tokyo"))
一覧 = [["顧客ID", "会社", "組", "担当", "状態"], ["X001", "作り物の会社1", "A", "", ""]]
月の状況の頭 = ["顧客ID", "支給月", "原本", "集計", "取り込み", "計算", "確認ページ", "納品", "外した人", "突き合わせ", "止まりの理由",
           "タスクへのリンク", "更新日"]


def _事務所(移した=True, 月の表=True):
    d = 作り物のDrive()
    r = d.根を作る("給与計算")
    管 = d.シートを作る(r, 型の口.Driveの名("管理表"))
    月 = [list(月の状況の頭)]
    if not 移した:
        月.append(["X001", "2099.10支給（9月分）", "済", "", "", "", "", "", "", "", "", "", "2099-10-05"])
    d.物[管]["タブ"] = {型の口.タブの名("管理表", "会社"): [list(x) for x in 一覧], "1_月の状況": 月,
                     "7_段": [["顧客ID", "支給月", "回", "段", "足りない物", "次にやること", "更新日"]],
                     形.前の形の既定のタブ: [], 形.既定のタブ: [],
                     表.Driveのタブ("出した物"): [["顧客ID", "支給月", "回", "物", "更新日"]],
                     型の口.タブの名("管理表", "置き場"): [型の口.見出し("管理表", "置き場")]}
    if 月の表:
        d.物[管]["タブ"][表.Driveのタブ(表.月の表)] = [表.見出し(表.月の表)]
    版を置く(d, 管)
    return d, r, 管


def _字(d):
    return json.dumps(d.物, ensure_ascii=False, sort_keys=True, default=str)


def _履歴の物(d, r):
    h = d.名で引く(r, 型の口.名("履歴"))
    return [x["name"] for x in d.子を並べる(h["id"])] if h else []


def test_乾いた回しは消さずに並べる(capsys):
    d, r, 管 = _事務所()
    前 = _字(d)
    assert 消.main(["--根", r], 口=d, 今=今) == 0
    out = json.loads(capsys.readouterr().out)
    assert out["乾いた回し"] and out["済まない"] == []
    assert {x["タブ"] for x in out["消す"]} == {"1_月の状況", "7_段", 形.前の形の既定のタブ}
    assert _字(d) == 前


def test_移していない行が在れば何も消さない(capsys):
    d, r, 管 = _事務所(移した=False)
    前 = _字(d)
    assert 消.main(["--根", r, "--当てる"], 口=d, 今=今) == 3
    out = json.loads(capsys.readouterr().out)
    assert out["済まない"] and "1_月の状況" in out["済まない"][0]
    assert _字(d) == 前


def test_月の表へ移し済みの行は移した物と数えて消せる(capsys):
    """前の形の月の行を 月の表 へ移した後は、その行が「既に在る」になり消す命令を止めない（訳の字でなく 済み の印で見分ける）。"""
    d, r, 管 = _事務所(移した=False)
    月の表 = 消.月の表
    out = 月の表.移す(d, r, None, 今=今)
    assert len(out["足す"]) == 1
    月の表.移す(d, r, None, 当てる=True, 印=out["印"], 今=今)
    assert 月の表.移す(d, r, None, 今=今)["足す"] == []
    assert 消.main(["--根", r], 口=d, 今=今) == 0
    out = json.loads(capsys.readouterr().out)
    assert out["済まない"] == []
    assert "1_月の状況" in {x["タブ"] for x in out["消す"]}


def test_移し先が無ければ何も消さない(capsys):
    d, r, 管 = _事務所(月の表=False)
    前 = _字(d)
    assert 消.main(["--根", r, "--当てる"], 口=d, 今=今) == 3
    assert "移し先" in json.loads(capsys.readouterr().out)["済まない"][0]
    assert _字(d) == 前


def test_控えを置けなければ何も消さない(monkeypatch, capsys):
    d, r, 管 = _事務所()
    monkeypatch.setattr(d, "ファイルを置く", lambda *a, **k: (_ for _ in ()).throw(OSError("作り物の書けない")))
    assert 消.main(["--根", r, "--当てる"], 口=d, 今=今) == 3
    assert "控え" in capsys.readouterr().err
    assert "1_月の状況" in d.タブを並べる(管) and 形.前の形の既定のタブ in d.タブを並べる(管)


def test_当てると控えを置いてから消し_記録を残す(capsys):
    d, r, 管 = _事務所()
    assert 消.main(["--根", r], 口=d, 今=今) == 0
    印 = json.loads(capsys.readouterr().out)["印"]
    assert 消.main(["--根", r, "--当てる", "--印", 印], 口=d, 今=今) == 0
    out = json.loads(capsys.readouterr().out)
    assert out["当てた"]["消した数"] == 3
    タブ = d.タブを並べる(管)
    assert not {"1_月の状況", "7_段", 形.前の形の既定のタブ} & set(タブ)
    assert 表.Driveのタブ(表.月の表) in タブ and 形.既定のタブ in タブ
    名 = _履歴の物(d, r)
    assert out["当てた"]["控え"] in 名 and out["当てた"]["記録"] in 名
    h = d.名で引く(r, 型の口.名("履歴"))["id"]
    控え = json.loads(d.ファイルを読む(d.名で引く(h, out["当てた"]["控え"])["id"]))
    assert {x["タブ"] for x in 控え["タブ"]} == {"1_月の状況", "7_段", 形.前の形の既定のタブ}
    assert 消.main(["--根", r], 口=d, 今=今) == 0   # もう一度回しても消す物は無い
    assert json.loads(capsys.readouterr().out)["消す"] == []


def test_印が違えば消さない(capsys):
    d, r, 管 = _事務所()
    前 = _字(d)
    assert 消.main(["--根", r, "--当てる", "--印", "0" * 16], 口=d, 今=今) == 3
    assert _字(d) == 前


def test_消しの開いていない口はタブを消せない():
    d, r, 管 = _事務所()
    with pytest.raises(drive口.消せない):
        d.タブを消す(管, "7_段", [["顧客ID"]])


def test_作り物の口はタブの名を入れ替え並べ直せる():
    d, r, 管 = _事務所()
    d.タブの名を変える(管, [("1_月の状況", "7_段"), ("7_段", "1_月の状況")])
    assert d.表を読む(管, drive口.範囲("7_段"))[0][:2] == ["顧客ID", "支給月"]
    並び = list(reversed(d.タブを並べる(管)))
    d.タブの並びを変える(管, 並び)
    assert d.タブを並べる(管) == 並び
