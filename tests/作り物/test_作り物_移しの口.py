"""回帰の見張り（段 1 の親の決め・2026-12-01）: 「移してから版を書く」の順を通す口（drive口.移しを開く）。値は全部作り物。

- 移しの命令（drive口.移しの命令 の表）の口だけ、Drive の版がパックの版より前の正しい印なら版の照らしを通す。
  空・読めない・パックより新しい・印の形でない は止める。ほかの命令は同じ版でなければ止める（同じ口・同じ根でも覚えない）
- 作業中のパック（+未リリース）は、この口でも写しの印の在る Drive だけ（本番は止める）
- 表の外の命令は口を開けない・口を開く名が出るのは表の命令（と drive口）だけ・表の命令はどれも自分の名で開く
- 通しで: 前の版の写しに作業中のパックで 移しの点検 → 移しを当てる → --Driveの版を書く が通り、その前は月を回す・出す（会社の置き場）が止まる
"""
import importlib.util
import json
import re
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

import pytest

import drive口
from drive口 import 置き場 as 置き場の口
from drive口.作り物 import 作り物のDrive
from 初期設定 import 型の口
from 道具.移し import 既定のタブ as 既定の移し
import 作り物の顧客ID as 顧客  # noqa: E402
from 作り物のDriveの版 import 版を置く

根 = Path(__file__).resolve().parents[2]
今 = datetime(2099, 3, 10, 9, 30, 0, tzinfo=ZoneInfo("Asia/Tokyo"))
作業中 = "v0.9+未リリース"


def _読む(名, path):
    s = importlib.util.spec_from_file_location(名, path)
    m = importlib.util.module_from_spec(s)
    s.loader.exec_module(m)
    return m


当 = _読む("移しを当てる_移しの口", 根 / "道具" / "移しを当てる.py")
組 = _読む("移しの点検の試験_移しの口", Path(__file__).resolve().parents[1] / "移し" / "test_作り物_移しの点検.py")
組.書けない作り物 = 作り物のDrive   # 当てる試験は書ける作り物で組む
点 = 当.点


def _管理表(d):
    return next(i for i, x in d.物.items() if x["name"] == 型の口.Driveの名("管理表") and "タブ" in x)


def _前の版の事務所(Drive="v0.1", *, 写し=True):
    d, r = 組._事務所(状態="")
    版を置く(d, _管理表(d), Drive, 写し=写し)
    if not 写し:   # 組んだ事務所は写しの印を置く＝本番にするには印の行を外す
        所 = 型の口.Driveの版の所()
        既定 = d.物[_管理表(d)]["タブ"][型の口.タブの名(所["シート"], 所["タブ"])]
        既定[:] = [x for x in 既定 if not (x and x[0] == 所["写しの項目"])]
    return d, r


@pytest.mark.parametrize("Drive, パック, 写し, 前", [
    ("v0.1", "v0.9", False, True),
    ("v0.9", "v1.0+未リリース", False, True),
    ("v0.9", "v0.10", False, True),          # 字でなく数で比べる
    ("v0.9", "v0.9", False, False),          # 同じは前でない（ふつうの照らしで通る）
    ("v1.0", "v0.9", False, False),          # 新しい
    ("", "v0.9", False, False),
    ("0.1", "v0.9", False, False),            # 印の形でない
    ("v0.1 ", "v0.9", False, True),
    ("v0.1+未リリース", "v0.9", False, False),  # 本番に作業中の字は印でない
    ("v0.1+未リリース", "v0.9", True, True),    # 写しには前の作業中のパックが書いた字が在りうる
    ("v0.1-rc", "v0.9", True, False),
    ("v0.9", "v0.9+未リリース", True, True),    # 作業中のパックは出した同じ版の後＝写しを移せる
    ("v0.9+未リリース", "v0.9+未リリース", True, False),  # 同じ作業中は前でない（ふつうの照らしで通る）
    ("v0.9+未リリース", "v0.9", True, True),    # 作業中が書いた写しは出した同じ版より前（V14・出した版のパックが写しを移せる）
    ("v0.65.0+未リリース", "v0.65.0", True, True),  # 前の Drive が書いた vX.Y.Z+未リリース の写しも同じ
    ("v0.65.0+未リリース", "v0.65.0", False, False),  # 本番に作業中の字は印でない（写しだけ）
    ("v0.65+未リリース", "v0.64", True, False),  # 数が新しい作業中の写しは前でない
    ("v1.0", "v0.9+未リリース", True, False),
])
def test_前の版か(Drive, パック, 写し, 前):
    assert 置き場の口.前の版か(Drive, パック, 写し=写し) is 前


@pytest.mark.parametrize("パック, Drive, 写し, 移しは通る", [
    (作業中, "v0.1", True, True),        # 作業中 × 前の版の写し
    (作業中, "v0.1", False, False),      # 作業中 × 本番＝移しでも止める
    (作業中, "v0.9", True, True),        # 作業中 × 出した同じ版の写し（作業中は後の中身）
    (作業中, "v0.9", False, False),      # 作業中 × 同じ版の本番＝止める
    ("v0.9", "v0.1", False, True),     # 版の印のパック × 前の版の本番
    ("v0.9", "v1.0", True, False),     # 新しい
    ("v0.9", "", True, False),           # 空
    ("v0.9", "v0-0-1", True, False),     # 印の形でない
])
def test_移しの口だけ前の版を通し_ほかの命令は止まる(monkeypatch, パック, Drive, 写し, 移しは通る):
    monkeypatch.setattr(型の口, "形の版", lambda: パック)
    d, r = _前の版の事務所(Drive, 写し=写し)
    移す = drive口.移しを開く(d, "道具/移しの点検.py")
    if 移しは通る:
        assert 型の口.Driveの名("管理表") in 置き場の口.事務所の物(移す, r)
    else:
        with pytest.raises(置き場の口.版が違う):
            置き場の口.事務所の物(移す, r)
    for _ in range(2):   # 移しが通った後も、ほかの命令（包まない口）は止まる（通したのを覚えない）
        with pytest.raises(置き場の口.版が違う):
            置き場の口.事務所の物(d, r)
        with pytest.raises(置き場の口.版が違う):
            置き場の口.会社の置き場(d, r, 顧客.自社)


def test_表の外の命令は移しの口を開けない():
    d, r = _前の版の事務所()
    for 命令 in ("出口/出す.py", "出口/出す.py --写しを作る", "月次/段の関所.py", "道具/移しの点検"):
        with pytest.raises(drive口.版が違う):
            drive口.移しを開く(d, 命令)


def test_移しの口を開く名は表の命令だけに在り_どれも自分の名で開く():
    式 = re.compile(r"移しを開く\(")
    出る = {}
    for p in 根.rglob("*.py"):
        道 = p.relative_to(根)
        if {"tests", ".git"} & set(道.parts) or 道.parts[0] == "drive口":
            continue
        字 = p.read_text(encoding="utf-8")
        if 式.search(字):
            出る[str(道)] = 字
    assert sorted(出る) == sorted(drive口.移しの命令)
    for 道, 字 in 出る.items():
        名たち = set(re.findall(r'移しを開く\([^"]*"([^"]+)"\s*[,)]', 字, re.S))
        assert 名たち == {道}, (道, 名たち)
    for 鍵, 訳 in drive口.移しの命令.items():
        assert (根 / 鍵).is_file() and len(訳.strip()) >= 10


def test_包んでも移しの口と分かる():
    d, r = _前の版の事務所()
    移す = drive口.移しを開く(d, "道具/移しを当てる.py")
    包んだ = 点.読む口(drive口.消しを開く(drive口.記録する口(移す, "作り物の命令"), "道具/移しを当てる.py"))
    assert drive口.移しの命令か(包んだ) == "道具/移しを当てる.py"
    assert drive口.移しの命令か(d) is None
    assert drive口.移しを開く(移す, "道具/移しを当てる.py") is 移す   # 2 度包まない


def test_通しで_前の版の写しに作業中のパックで移して版を書くと_ほかの命令も通る(monkeypatch, capsys):
    monkeypatch.setattr(型の口, "形の版", lambda: 作業中)
    d, r = _前の版の事務所("v0.1", 写し=True)
    with pytest.raises(置き場の口.版が違う):   # 移す前: 月を回す・出す（会社の置き場）は止まる
        置き場の口.会社の置き場(d, r, 顧客.自社)
    assert 点.点検(drive口.移しを開く(d, "道具/移しの点検.py"), r)   # 移しの点検（読むだけ）が通る
    assert 当.main(["--根", r], 口=d, 今=今) == 0                   # 乾いた回し
    out = json.loads(capsys.readouterr().out)
    assert 当.main(["--根", r, "--当てる", "--印", out["印"]], 口=d, 今=今) == 0   # 移しを当てる
    capsys.readouterr()
    with pytest.raises(置き場の口.版が違う):   # 移し終えても版を書くまでは止まる
        置き場の口.会社の置き場(d, r, 顧客.自社)
    assert 当.main(["--根", r, "--Driveの版を書く", "--当てる"], 口=d, 今=今.replace(minute=31)) == 0   # 控えの名を分ける
    assert 置き場の口.Driveの版を読む(d, {型の口.Driveの名("管理表"): _管理表(d)}) == 作業中
    assert 置き場の口.会社の置き場(d, r, 顧客.自社)   # 版を書いた後は、ほかの命令も通る


def test_通しでも本番の前の版は作業中のパックで移せない(monkeypatch, capsys):
    monkeypatch.setattr(型の口, "形の版", lambda: 作業中)
    d, r = _前の版の事務所("v0.1", 写し=False)
    assert 当.main(["--根", r], 口=d, 今=今) == 2
    assert "写しの印が無い" in capsys.readouterr().err


def _旧既定だけ(版="v0.1", *, 写し=True):
    """版の読取りに要る管理表の行だけ。旧タブの名は移しの部品から引く。"""
    d = 作り物のDrive()
    r = d.根を作る("作り物の事務所")
    sid = d.シートを作る(r, 型の口.Driveの名("管理表"))
    所 = 型の口.Driveの版の所()
    g = [[所["項目の列"], 所["値の列"], "適用開始"], [所["項目"], 版, ""]]
    if 写し:
        g.append([所["写しの項目"], "作り物の写し", ""])
    d.物[sid]["タブ"] = {既定の移し.形.前の形の既定のタブ: g}
    return d, r, sid, g


def _更新の口(d, *, 初回=False):
    return drive口.移しを開く(d, "道具/移しを当てる.py", 前のタブ=既定の移し.前のタブを引く, 初回=初回)


def test_旧既定の版と写しは移行文脈だけが読み_版を先に書かない(monkeypatch):
    monkeypatch.setattr(型の口, "形の版", lambda: 作業中)
    d, r, sid, _ = _旧既定だけ()
    前 = json.dumps(d.物, ensure_ascii=False, sort_keys=True, default=repr)
    間 = _更新の口(d)
    物 = 置き場の口.事務所の物(間, r)
    assert 置き場の口.Driveの版と写しを読む(間, 物) == ("v0.1", "作り物の写し")
    assert json.dumps(d.物, ensure_ascii=False, sort_keys=True, default=repr) == 前
    for 口 in (d, drive口.移しを開く(d, "道具/移しの点検.py")):
        with pytest.raises(置き場の口.版が違う, match="読めない"):
            置き場の口.事務所の物(口, r)
    assert 既定の移し.新しいタブ() not in d.タブを並べる(sid)


@pytest.mark.parametrize("版, 写し, 初回, 通る", [
    ("", True, False, False),
    ("", True, True, True),
    ("", False, True, False),
    ("v1.0", True, True, False),
    ("v0-0-1", True, True, False),
])
def test_初回の空版だけを名指しで通し_写しと版の保護は残る(monkeypatch, 版, 写し, 初回, 通る):
    monkeypatch.setattr(型の口, "形の版", lambda: 作業中)
    d, r, _, _ = _旧既定だけ(版, 写し=写し)
    間 = _更新の口(d, 初回=初回)
    if 通る:
        assert 置き場の口.事務所の物(間, r)
    else:
        with pytest.raises(置き場の口.版が違う):
            置き場の口.事務所の物(間, r)
    with pytest.raises(置き場の口.版が違う):
        置き場の口.事務所の物(d, r)


@pytest.mark.parametrize("新しい行", [[], [0], [0, 1], [0, 2]])
def test_新タブを作る途中で止まっても旧版と写しを読める(monkeypatch, 新しい行):
    monkeypatch.setattr(型の口, "形の版", lambda: 作業中)
    d, r, sid, g = _旧既定だけ()
    d.物[sid]["タブ"][既定の移し.新しいタブ()] = [list(g[i]) for i in 新しい行]
    間 = _更新の口(d)
    物 = 置き場の口.事務所の物(間, r)
    assert 置き場の口.Driveの版と写しを読む(間, 物) == ("v0.1", "作り物の写し")
    assert 既定の移し.移す案(g, d.物[sid]["タブ"][既定の移し.新しいタブ()])["足す"]


@pytest.mark.parametrize("格子, 途中", [
    ([["項目"]], True),
    ([["", "今の値"]], True),
    ([["項目", "作り物の別の列"]], False),
    ([["項目"], [0]], False),
    ([["項目"], ["作り物の値"]], False),
])
def test_旧見出しと位置と字の同じ書きかけだけ再開できる(monkeypatch, 格子, 途中):
    monkeypatch.setattr(型の口, "形の版", lambda: 作業中)
    d, r, sid, g = _旧既定だけ()
    d.物[sid]["タブ"][既定の移し.新しいタブ()] = 格子
    assert drive口.見出しを移す途中か(g, 格子) is 途中
    if 途中:
        assert 置き場の口.事務所の物(_更新の口(d), r)
        案 = 既定の移し.移す案(g, 格子)
        assert 案["作る"] == g[0] and 案["消す"] == []
    else:
        with pytest.raises(置き場の口.版が違う):
            置き場の口.事務所の物(_更新の口(d), r)


@pytest.mark.parametrize("壊す", ["旧見出し", "新見出し", "見出し重複", "版重複", "写し重複"])
def test_初回の移行でも読めない形は空版として通さない(monkeypatch, 壊す):
    monkeypatch.setattr(型の口, "形の版", lambda: 作業中)
    d, r, sid, g = _旧既定だけ("")
    if 壊す == "旧見出し":
        g[0] = ["作り物の別の列"]
    elif 壊す == "新見出し":
        d.物[sid]["タブ"][既定の移し.新しいタブ()] = [["作り物の別の列"]]
    elif 壊す == "見出し重複":
        g[0].append(g[0][1])
    else:
        g.append(list(g[1 if 壊す == "版重複" else 2]))
    with pytest.raises(置き場の口.版が違う, match="読めない"):
        置き場の口.事務所の物(_更新の口(d, 初回=True), r)


def test_移行文脈は包みを越えて保ち_同じ版の成功も覚えない(monkeypatch):
    monkeypatch.setattr(型の口, "形の版", lambda: 作業中)
    d, r, _, g = _旧既定だけ(作業中)
    間 = _更新の口(d, 初回=True)
    包み = 点.読む口(drive口.記録する口(間, "作り物の命令"))
    assert drive口.移しを開く(包み, "道具/移しを当てる.py") is 包み
    assert drive口.移しの前のタブ(包み) is 既定の移し.前のタブを引く
    assert drive口.移しの初回か(包み) and not drive口.移しの初回か(d)
    assert 置き場の口.事務所の物(包み, r)
    g[1][1] = "v1.0"
    with pytest.raises(置き場の口.版が違う):
        置き場の口.事務所の物(包み, r)


def test_既定の移しは版の値を保ち_違う版や写しを消さない():
    _, _, _, g = _旧既定だけ()
    案 = 既定の移し.移す案(g, [])
    assert [r for _, r in 案["足す"]] == g[1:]
    assert 案["消す"] == []
    assert 既定の移し.移す案(g, g)["消す"] == [2, 3]
    違う = [list(x) for x in g]
    違う[1][1], 違う[2][1] = "v0.9", "別の作り物の写し"
    案 = 既定の移し.移す案(g, 違う)
    assert 案["消す"] == [] and 案["足す"] == [] and len(案["問い"]) == 2
    重なる = [list(x) for x in g]
    重なる[0].extend(["作り物の非公開値", "作り物の非公開値"])
    案 = 既定の移し.移す案(重なる, g)
    assert 案["問い"] and not 案["足す"] and not 案["消す"] and 案["作る"] is None
    assert "作り物の非公開値" not in json.dumps(案, ensure_ascii=False)
