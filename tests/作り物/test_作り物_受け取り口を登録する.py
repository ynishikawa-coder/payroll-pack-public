"""作り物の Drive の上で、出口/出す.py --受け取り口を登録する が管理表「置き場」へ 1 社の受け取り口の行を足すこと
（乾いた回しは書かない・印が違えば書かない・書く前に 9_履歴 へ記録・2 度目は何もしない・違う ID・一覧に無い顧客ID は問いで止める）。
値は全部作り物。"""
import importlib.util
import json
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

import pytest

from drive口.作り物 import 作り物のDrive
from 初期設定 import 型の口
from 管理表 import 管理表
import 作り物の顧客ID as 顧客  # noqa: E402

根 = Path(__file__).resolve().parents[2]


def _読む(名, path):
    s = importlib.util.spec_from_file_location(名, path)
    m = importlib.util.module_from_spec(s)
    s.loader.exec_module(m)
    return m


受 = _読む("出す_受け取り口", 根 / "出口" / "出す.py")
組 = _読む("移しの点検の試験_借り_受", Path(__file__).resolve().parents[1] / "移し" / "test_作り物_移しの点検.py")
組.書けない作り物 = 作り物のDrive
今 = datetime(2099, 3, 10, 9, 30, 0, tzinfo=ZoneInfo("Asia/Tokyo"))
ID = "作り物の受け取り口のid"


def _置き場の格子(d):
    k = next(x for x in d.物.values() if x["name"] == 型の口.Driveの名("管理表") and "タブ" in x)
    return k["タブ"][管理表.Driveのタブ("置き場")]


def _受け取り口の行(d):
    g = _置き場の格子(d)
    return [dict(zip(g[0], r)) for r in g[1:] if dict(zip(g[0], r)).get("物") == 管理表.受け取り口]


def _写し(d):
    return json.dumps({i: {k: v for k, v in x.items() if k != "版"} for i, x in d.物.items()},
                      ensure_ascii=False, sort_keys=True, default=repr)


def _回す(d, r, *a, 顧客ID=顧客.自社, id=ID):
    return 受.main(["--受け取り口を登録する", "--根", r, "--顧客ID", 顧客ID, "--ID", id, *a], 口=d, 今=今)


def _記録たち(d):
    return [json.loads(x["中身"]) for x in d.物.values() if x["name"].startswith(受.受け取り口の記録の頭)]


def _印(d, r, capsys, **kw):
    assert _回す(d, r, **kw) == 0
    return json.loads(capsys.readouterr().out)["印"]


def test_乾いた回しは何も書かず_足す行の数だけ出し_IDを出さない(capsys):
    d, r = 組._事務所()
    前 = _写し(d)
    assert _回す(d, r) == 0
    assert _写し(d) == 前
    out = json.loads(capsys.readouterr().out)
    assert out["乾いた回し"] and out["足す行の数"] == 1 and out["問い"] == [] and out["顧客ID"] == 顧客.自社
    字 = json.dumps(out, ensure_ascii=False)
    assert ID not in 字 and "作り物-" not in 字   # 受け取り口の id・Drive の id を出さない


def test_印が無いか違えば書かない(capsys):
    d, r = 組._事務所()
    前 = _写し(d)
    assert _回す(d, r, "--当てる") == 3
    assert _回す(d, r, "--当てる", "--印", "0" * 16) == 3
    assert _写し(d) == 前 and not _記録たち(d)


def test_当てると会社の一覧の会社と組で1行足し_済んだ記録を1つ残し_2度目は何もしない(capsys):
    d, r = 組._事務所()
    印 = _印(d, r, capsys)
    assert _回す(d, r, "--当てる", "--印", 印) == 0
    行 = _受け取り口の行(d)
    assert len(行) == 1
    assert {k: 行[0][k] for k in ("顧客ID", "会社", "組", "物", "ID")} == {
        "顧客ID": 顧客.自社, "会社": "作り物A", "組": "作り物の組", "物": "受け取り口", "ID": ID}
    記録 = _記録たち(d)
    assert len(記録) == 1 and 記録[0]["状態"] == "済んだ" and 記録[0]["足した行の数"] == 1
    assert ID not in json.dumps(記録, ensure_ascii=False)
    capsys.readouterr()
    前 = _写し(d)
    out_印 = _印(d, r, capsys)
    assert _回す(d, r, "--当てる", "--印", out_印) == 0
    assert _写し(d) == 前   # 同じ ID で在れば何も書かない・記録も増えない


def test_違うIDで在れば書き換えず問いで止める(capsys):
    d, r = 組._事務所()
    assert _回す(d, r, "--当てる", "--印", _印(d, r, capsys)) == 0
    capsys.readouterr()
    前 = _写し(d)
    assert _回す(d, r, id="作り物の別のid") == 3
    out = json.loads(capsys.readouterr().out)
    assert out["足す行の数"] == 0 and "別の ID で登録が在る" in out["問い"][0]["訳"]
    assert "作り物の別のid" not in json.dumps(out, ensure_ascii=False) and ID not in json.dumps(out, ensure_ascii=False)
    assert _回す(d, r, "--当てる", "--印", out["印"], id="作り物の別のid") == 3
    assert _写し(d) == 前


def test_会社の一覧に無い顧客IDは問いで止め書かない(capsys):
    d, r = 組._事務所()
    前 = _写し(d)
    assert _回す(d, r, 顧客ID="作り物の無い顧客") == 3
    out = json.loads(capsys.readouterr().out)
    assert "会社の一覧に無い" in out["問い"][0]["訳"] and out["問い"][0]["所"].endswith("/会社")
    assert _写し(d) == 前 and not _記録たち(d)


def test_最初の書きの前に当て中の記録が在り_落ちたら同じ記録を止まったにする(capsys):
    d, r = 組._事務所()
    印 = _印(d, r, capsys)
    見た = {}
    for m in ("表へ書く", "表へ足す", "タブを足す", "行を消す", "式を書く", "格子を広げる"):
        def 落ちる(*a, **k):
            見た.setdefault("記録", _記録たち(d))
            raise RuntimeError("作り物の落ち")
        setattr(d, m, 落ちる)
    assert _回す(d, r, "--当てる", "--印", 印) != 0
    assert len(見た["記録"]) == 1 and 見た["記録"][0]["状態"].startswith("当て中")
    後 = _記録たち(d)
    assert len(後) == 1 and 後[0]["状態"] == "止まった"
    assert not _受け取り口の行(d)


# ---- 純な口（管理表.受け取り口を登録する）

def _格子(置き場=(), 会社=(("001", "作り物A", "作り物の組"),)):
    鍵 = 型の口.顧客IDの列()
    hc = 管理表.見出し("会社")
    hp = 管理表.見出し("置き場")
    一覧 = [hc, *[[{鍵: c, "会社": n, "組": g}.get(x, "") for x in hc] for c, n, g in 会社]]
    置 = [hp, *[[dict(zip((鍵, "会社", "組", "物", "ID"), p)).get(x, "") for x in hp] for p in 置き場]]
    return 置, 一覧


def test_純な口は会社と組を一覧から写した行を足す手順を返す():
    置, 一覧 = _格子()
    r = 管理表.受け取り口を登録する({"置き場": 置, "会社の一覧": 一覧, "顧客ID": "001", "ID": "作り物-x"})
    assert r["問い"] == [] and len(r["手順"]) == 1
    手 = r["手順"][0]
    assert 手["する"] == "行を足す" and 手["値"][0]["会社"] == "作り物A" and 手["値"][0]["組"] == "作り物の組"
    assert len(r["後の表"]) == len(置) + 1


def test_純な口は同じIDなら何もせず_違うIDなら問い():
    置, 一覧 = _格子(置き場=(("001", "作り物A", "作り物の組", "受け取り口", "作り物-x"),))
    同じ = 管理表.受け取り口を登録する({"置き場": 置, "会社の一覧": 一覧, "顧客ID": "001", "ID": "作り物-x"})
    assert 同じ["手順"] == [] and 同じ["問い"] == []
    違う = 管理表.受け取り口を登録する({"置き場": 置, "会社の一覧": 一覧, "顧客ID": "001", "ID": "作り物-y"})
    assert 違う["手順"] == [] and len(違う["問い"]) == 1 and "作り物-y" not in 違う["問い"][0]["訳"]


@pytest.mark.parametrize("入力", [
    {"会社の一覧": [], "顧客ID": "001", "ID": "a"},
    {"置き場": [], "顧客ID": "001", "ID": "a"},
    {"置き場": [], "会社の一覧": [], "顧客ID": "", "ID": "a"},
    {"置き場": [], "会社の一覧": [], "顧客ID": "001", "ID": "a b"},
    {"置き場": [], "会社の一覧": [], "顧客ID": "001", "ID": "a/b"},
])
def test_純な口は渡らないタブや形の違う値を拒む(入力):
    with pytest.raises(管理表.拒む):
        管理表.受け取り口を登録する(入力)
