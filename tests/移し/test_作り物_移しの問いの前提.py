"""前の形の 1_問い（列 前提 が無い）に列を足す移し。作り物の事務所だけ。

- 前提 は型（初期設定/型.json）の 1_問い の列＝型の列を足す共通の部品（道具/移し/マスタのタブと列.py）が、
  誤り「質問と回答の列が無い」と見出しの右の端の次へ列の名を書く案を出す（値は空のまま・推さない・専用の部品を持たない）。
- 当てると列が在り、もう一度回しても何も変えない（2 度目は 無い）。収まるまでパックの版は記さない。列だけ書いて止まった途中からも再開できる。
- 前提の空の問いは移しで問わない＝出し直す口がその問いを名指しして止める（tests/確認ページ/test_確認ページ_出し直す.py）。
"""
import importlib.util
import json
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

from drive口.作り物 import 作り物のDrive
from 初期設定 import 型の口
import 作り物の顧客ID as 顧客  # noqa: E402

根 = Path(__file__).resolve().parents[2]


def _読む(名, path):
    s = importlib.util.spec_from_file_location(名, path)
    m = importlib.util.module_from_spec(s)
    s.loader.exec_module(m)
    return m


当 = _読む("移しを当てる_問いの前提", 根 / "道具" / "移しを当てる.py")
組 = _読む("移しの点検の試験_問いの前提", Path(__file__).with_name("test_作り物_移しの点検.py"))
組.書けない作り物 = 作り物のDrive
形 = _読む("移しの新しい形_問いの前提", 根 / "道具" / "移し" / "_新しい形.py")   # 既定のタブの名
今 = datetime(2099, 3, 10, 9, 30, 0, tzinfo=ZoneInfo("Asia/Tokyo"))
問 = 型の口.名("質問と回答")
列 = "前提"


def _シート(d, 名):
    return next(i for i, x in d.物.items() if x["name"] == 名 and "タブ" in x)


def _問いのタブ(d):
    return d.物[_シート(d, 型の口.Driveの名("質問と回答"))]["タブ"][型の口.タブの名(問, "問い")]


def _前の形の事務所():
    """1_問い に 前提 の列が無い作り物の事務所（版は前の版＝移す）。"""
    d, r = 組._事務所(月の表=("2099.03支給（2月分）",),
                     問い=({"問いの鍵": "作り物の問い1", "顧客ID": 顧客.自社, "問いの文": "作り物の問い", "状態": "まだ聞いていない"},))
    q = _問いのタブ(d)
    k = q[0].index(列)
    q[:] = [[v for n, v in enumerate(x) if n != k] for x in q]
    for 行 in d.物[_シート(d, 型の口.Driveの名("管理表"))]["タブ"][形.既定のタブ][1:]:
        if 行[0] == 型の口.Driveの版の所()["項目"]:
            行[1] = "v0.0.1"
    return d, r


def _写し(d):
    return json.dumps({i: {k: v for k, v in x.items() if k != "版"} for i, x in d.物.items()},
                      ensure_ascii=False, sort_keys=True, default=repr)


def _回す(d, r, *a, capsys):
    n = 当.main(["--根", r, *a], 口=d, 今=今)
    return n, capsys.readouterr().out


def test_前提の列の無い1_問いは誤りと右の端へ列の名を書く案を出し_前提を問わない(capsys):
    d, r = _前の形の事務所()
    n, out = _回す(d, r, "--Driveの版を書く", capsys=capsys)
    移行 = json.loads(out)["移行"]
    案 = 移行["最初の案"]["事務所"]
    頭 = _問いのタブ(d)[0]
    assert [(x["タブ"], x["セル"], x["値"], x["前"]) for x in 案["書く"] if x.get("列") == 列] == \
        [(型の口.タブの名(問, "問い"), f"{chr(ord('A') + len(頭))}1", 列, "")], 案
    assert "事務所: 質問と回答の列が無い（1 件）" in 移行["残り"]
    assert not any(x.get("列") == 列 for x in 案["問う物"])   # 空の前提は問わない（推さない）


def test_当てると列が在り_2度目は何も変えず_収まるまで版を記さない(capsys):
    d, r = _前の形の事務所()
    前 = _写し(d)
    n, out = _回す(d, r, "--Driveの版を書く", capsys=capsys)
    assert n == 0 and json.loads(out)["Drive の版"]["する"] == "書く", out   # 既定のタブは今の形＝版の行を書く（移す は既定のタブが旧形の時）
    assert _写し(d) == 前   # 試しは書かない
    所 = 型の口.Driveの版の所()
    版 = lambda: {x[0]: x[1] for x in d.物[_シート(d, 型の口.Driveの名("管理表"))]["タブ"][形.既定のタブ][1:]}[所["項目"]]
    assert 版() == "v0.0.1"
    n, out = _回す(d, r, "--Driveの版を書く", "--当てる", capsys=capsys)
    assert n == 0 and json.loads(out)["完了"], out
    q = _問いのタブ(d)
    assert q[0].count(列) == 1 and q[0][-1] == 列 and q[1][q[0].index("問いの文")] == "作り物の問い"
    assert 版() == 型の口.形の版()
    n, out = _回す(d, r, "--Driveの版を書く", capsys=capsys)
    assert n == 0 and json.loads(out)["Drive の版"]["する"] == "無い", out


def test_列だけ書いて止まった途中から再開すると列を2つにせず版を記す(capsys):
    d, r = _前の形の事務所()
    q = _問いのタブ(d)
    q[0].append(列)   # 前の回し: 前提 の列の名を書いた所で止まった（ほかのタブと版はまだ）
    所 = 型の口.Driveの版の所()
    版 = lambda: {x[0]: x[1] for x in d.物[_シート(d, 型の口.Driveの名("管理表"))]["タブ"][形.既定のタブ][1:]}[所["項目"]]
    n, out = _回す(d, r, "--Driveの版を書く", capsys=capsys)
    案 = json.loads(out)["移行"]["最初の案"]["事務所"]
    assert not any(x.get("列") == 列 for x in 案["書く"]), 案   # 在る列は書き直さない
    assert 版() == "v0.0.1"
    n, out = _回す(d, r, "--Driveの版を書く", "--当てる", capsys=capsys)
    assert n == 0 and json.loads(out)["完了"], out
    assert _問いのタブ(d)[0].count(列) == 1 and 版() == 型の口.形の版()


def test_当てる途中は束ごとに進みの行を出し_何社目かと会社だけを書く(capsys):
    d, r = _前の形の事務所()
    n = 当.main(["--根", r, "--Driveの版を書く", "--当てる"], 口=d, 今=今)
    err = capsys.readouterr().err
    行 = [x for x in err.splitlines() if x.startswith("当てる: 書く ")]
    assert n == 0 and 行, err
    assert 行[0].startswith("当てる: 書く 1/") and 行[-1].split()[2].split("（")[0].split("/")[0] == 行[-1].split()[2].split("（")[0].split("/")[1], 行
    assert all("（" in x and x.endswith("）") for x in 行), 行
