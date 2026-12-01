"""月次/段の関所.py（月の表の 前の段の 済んだ日 を見て通す・止まり を書く 1 か所）と、書く命令が関所を通る道の試験。値は作り物だけ。

防ぐ故障: 前の段の 済んだ日 が空なのに次の段へ進む／前の形で済み の月を回す（書く）／止まり が 止めた の月を進める／
  別の顧客ID×支給年月×回 の行で通す／止める が 止まり・止まりの訳 を書かない／関所が 済んだ日 を書く／
  書く手順を当てる が関所を通らずに書く・飛ばした月に書く／⑤計算 の 済んだ日 が書かれない。
調べる は純（Drive を開かない）。入る・止める・書く手順を当てる は作り物の Drive（drive口.作り物）の管理表「月の表」で試す。
"""
import io
import json
import sys
from pathlib import Path

import pytest

根 = Path(__file__).resolve().parents[2]
if str(根) not in sys.path:
    sys.path.insert(0, str(根))

import drive口  # noqa: E402
from drive口.作り物 import 作り物のDrive  # noqa: E402
from 月次 import 段の関所 as 関  # noqa: E402
from 月次 import 月の表 as 月  # noqa: E402
from 管理表 import 管理表 as 表  # noqa: E402
import 作り物の顧客ID as 顧客  # noqa: E402

顧客ID, 会社, 組 = 顧客.自社, "作り物の会社", "作り物の組"
段 = 表.段たち
_月の表 = drive口.範囲(表.Driveのタブ(表.月の表))


def 行(**済み) -> dict:
    """月の表の 1 行（作り物）。済み は {段の番号(1-6): 日} か 止まり・止まりの訳。"""
    r = {k: "" for k in 表.見出し(表.月の表)}
    r.update({"顧客ID": 顧客ID, "会社": 会社, "組": 組, "支給年月": "209901", "回": "月"})
    for k, v in 済み.items():
        r[段[int(k[1:]) - 1] if k.startswith("d") else k] = v
    return r


# ── 調べる（純）──
def test_段1は行が無くても通る():
    assert 関.調べる(None, 1, "作り物") is None


@pytest.mark.parametrize("n", [2, 3, 4, 5, 6])
def test_段2から先は行が無ければ止める(n):
    with pytest.raises(関.止めた, match=関.行が無い):
        関.調べる(None, n, "作り物")


@pytest.mark.parametrize("n", [2, 3, 4, 5, 6])
def test_前の段の済んだ日が1つでも空なら止める(n):
    済 = {f"d{i}": "20990105" for i in range(1, n)}
    assert 関.調べる(行(**済), n, "作り物")[段[0]] == "20990105"
    for 抜く in range(1, n):
        欠け = {k: v for k, v in 済.items() if k != f"d{抜く}"}
        with pytest.raises(関.止めた, match=関.前の段が済んでいない) as e:
            関.調べる(行(**欠け), n, "作り物")
        assert 段[抜く - 1] in str(e.value)


@pytest.mark.parametrize("n", [1, 2, 5, 6])
def test_前の形で済みの行は飛ばす(n):
    r = 行(**{f"d{i}": "" for i in range(1, 7)}, 止まり=表.前の形で済み)
    with pytest.raises(関.飛ばした, match=表.前の形で済み):
        関.調べる(r, n, "作り物")


def test_止まりが止めたの行は前の段が済んでいても止める():
    r = 行(d1="20990105", 止まり=表.止めた, 止まりの訳="作り物の訳")
    with pytest.raises(関.止めた, match="作り物の訳") as e:
        関.調べる(r, 2, "作り物")
    assert not isinstance(e.value, 関.飛ばした)


def test_止まりが段の名なら前の段が済んでいれば通る():
    assert 関.調べる(行(d1="20990105", 止まり=段[1], 止まりの訳="作り物"), 2, "作り物")


@pytest.mark.parametrize("v, 名", [("1", 段[0]), ("⑤", 段[4]), (段[5], 段[5]), (6, 段[5])])
def test_段の名は番号_丸数字_名を読む(v, 名):
    assert 関.段の名(v) == 名


@pytest.mark.parametrize("v", ["0", "7", "済み", ""])
def test_段の形の外は止める(v):
    with pytest.raises(関.止めた, match="形: 段は"):
        関.段の名(v)


# ── 作り物の Drive の月の表（入る・止める・外す）──
def 会社の置き場(口, 行たち=()):
    根id = 口.根を作る("給与計算")
    管 = 口.シートを作る(根id, "管理表", [表.Driveのタブ(表.月の表)])
    h = 表.見出し(表.月の表)
    口.表へ書く(管, drive口.範囲(表.Driveのタブ(表.月の表), "A1"), [h, *[[r.get(k, "") for k in h] for r in 行たち]])
    一覧 = 表.型の口.見出し("管理表", "会社")
    return {"管理表": 管, "給与計算": 根id, "会社": 会社, "組": 組, "顧客ID": 顧客ID,
            "会社の一覧の格子": [一覧, [{"顧客ID": 顧客ID, "会社": 会社, "組": 組, "状態": "毎月"}.get(c, "") for c in 一覧]]}


def 月の行(口, p):
    g = 口.表を読む(p["管理表"], _月の表)
    return [dict(zip(g[0], r)) for r in g[1:]]


def test_入るは月の表の行を読んで通す_別の支給年月_別の回では止める():
    口 = 作り物のDrive()
    p = 会社の置き場(口, [行(d1="20990105")])
    assert 関.入る(口, p, "209901", "月", 2)[段[0]] == "20990105"
    assert 関.入る(口, p, "2099-01", "給与", "2")["顧客ID"] == 顧客ID   # 字の形が違っても同じ行
    with pytest.raises(関.止めた, match=関.行が無い):
        関.入る(口, p, "209902", "月", 2)
    with pytest.raises(関.止めた, match=関.行が無い):
        関.入る(口, p, "209901", "賞与", 2)
    with pytest.raises(関.止めた, match=関.前の段が済んでいない):
        関.入る(口, p, "209901", "月", 3)


def test_入るは前の形で済みの行を飛ばす():
    口 = 作り物のDrive()
    p = 会社の置き場(口, [行(止まり=表.前の形で済み)])
    with pytest.raises(関.飛ばした):
        関.入る(口, p, "209901", "月", 5)


def test_止めるは止まりと訳を書き_済んだ日は書かず_外すで空にする():
    口 = 作り物のDrive()
    p = 会社の置き場(口, [行(d1="20990105")])
    assert 関.止める(口, p, "209901", "月", 表.止めた, "作り物の 訳")
    [r] = 月の行(口, p)
    assert (r["止まり"], r["止まりの訳"]) == (表.止めた, "作り物の 訳")
    assert [r[s] for s in 段] == ["20990105", "", "", "", "", ""]
    with pytest.raises(関.止めた, match="作り物の 訳"):
        関.入る(口, p, "209901", "月", 2)
    関.止める(口, p, "209901", "月", 2, "作り物の待ち")
    assert 月の行(口, p)[0]["止まり"] == 段[1]
    関.外す(口, p, "209901", "月")
    [r] = 月の行(口, p)
    assert (r["止まり"], r["止まりの訳"]) == ("", "")
    assert 関.入る(口, p, "209901", "月", 2)


def test_止めるは前の形で済みの行を書き換えない():
    口 = 作り物のDrive()
    p = 会社の置き場(口, [行(止まり=表.前の形で済み)])
    assert 関.止める(口, p, "209901", "月", 表.止めた, "作り物") == []
    assert 月の行(口, p)[0]["止まり"] == 表.前の形で済み


def test_命令は止めたら2_飛ばしたら3_通れば0(monkeypatch, capsys):
    import drive口.置き場 as 置
    口 = 作り物のDrive()
    p = 会社の置き場(口, [行(d1="20990105")])
    monkeypatch.setenv(関.drive口.根の変数名の既定, "作り物の根")
    monkeypatch.setattr(関.drive口, "開く", lambda **kw: 口)
    monkeypatch.setattr(置, "会社の置き場", lambda 口_, 根_, 会社_: p)
    基 = ["--会社", 顧客ID, "--支給年月", "209901", "--回", "月"]
    assert 関.main(["入る", "--段", "3", *基]) == 2
    assert 関.前の段が済んでいない in capsys.readouterr().out
    assert 関.main(["入る", "--段", "2", *基]) == 0
    capsys.readouterr()
    p2 = 会社の置き場(口, [行(止まり=表.前の形で済み)])
    monkeypatch.setattr(置, "会社の置き場", lambda 口_, 根_, 会社_: p2)
    assert 関.main(["入る", "--段", "2", *基]) == 3
    assert "飛ばした" in json.loads(capsys.readouterr().out)


# ── 書く命令（月次/書く手順を当てる.py）が自分で関所を通る ──
def _当てる口():
    import importlib.util
    s = importlib.util.spec_from_file_location("月次_書く手順を当てる_関所の試験", 根 / "月次" / "書く手順を当てる.py")
    m = importlib.util.module_from_spec(s)
    s.loader.exec_module(m)
    return m


def _当てる(monkeypatch, 口, p, argv, 手順=None):
    import drive口.置き場 as 置
    当 = _当てる口()
    monkeypatch.setenv(関.drive口.根の変数名の既定, "作り物の根")
    monkeypatch.setattr(関.drive口, "開く", lambda **kw: 口)
    monkeypatch.setattr(置, "会社の置き場", lambda 口_, 根_, 会社_: p)
    monkeypatch.setattr(sys, "stdin", io.StringIO(json.dumps(手順 if 手順 is not None else [])))
    return 当.main(["--会社", 顧客ID, *argv])


@pytest.mark.parametrize("足す, 訳", [([], "--段"), (["--段", "3"], 関.前の段が済んでいない), (["--段", "2", "--回", "賞与"], 関.行が無い)])
def test_書く手順を当てるは関所を通らないと何も書かない(monkeypatch, capsys, 足す, 訳):
    口 = 作り物のDrive()
    p = 会社の置き場(口, [行(d1="20990105")])
    前 = json.dumps(口.物, ensure_ascii=False, sort_keys=True, default=str)
    assert _当てる(monkeypatch, 口, p, ["--支給年月", "209901", *足す], [月.頼み(段[1], "209901", "月")]) == 2
    assert 訳 in capsys.readouterr().out
    assert json.dumps(口.物, ensure_ascii=False, sort_keys=True, default=str) == 前


def test_書く手順を当てるは前の形で済みの月を飛ばして3で終わり何も書かない(monkeypatch, capsys):
    口 = 作り物のDrive()
    p = 会社の置き場(口, [行(止まり=表.前の形で済み)])
    前 = json.dumps(口.物, ensure_ascii=False, sort_keys=True, default=str)
    assert _当てる(monkeypatch, 口, p, ["--支給年月", "209901", "--段", "5"]) == 3
    out = json.loads(capsys.readouterr().out)
    assert "飛ばした" in out and out["当てた"] == []
    assert json.dumps(口.物, ensure_ascii=False, sort_keys=True, default=str) == 前


def test_書く手順を当てるは関所を通った後に頼みの済んだ日を書く(monkeypatch, capsys):
    口 = 作り物のDrive()
    p = 会社の置き場(口, [行(d1="20990105")])
    assert _当てる(monkeypatch, 口, p, ["--支給年月", "209901", "--段", "2"], [月.頼み(段[1], "209901", "月")]) == 0, \
        capsys.readouterr().out
    [r] = 月の行(口, p)
    assert r[段[0]] == "20990105" and len(r[段[1]]) == 8 and r[段[2]] == ""


def test_書く手順を当てるは段5を当てた後に計算の済んだ日を書く(monkeypatch, capsys):
    口 = 作り物のDrive()
    p = 会社の置き場(口, [行(**{f"d{i}": "20990105" for i in range(1, 5)})])
    assert _当てる(monkeypatch, 口, p, ["--支給年月", "209901", "--段", "5"]) == 0, capsys.readouterr().out
    [r] = 月の行(口, p)
    assert len(r[段[4]]) == 8 and r[段[5]] == ""
    # ④ が空なら ⑤ は止まり、⑤ の 済んだ日 を書かない
    口2 = 作り物のDrive()
    p2 = 会社の置き場(口2, [行(**{f"d{i}": "20990105" for i in range(1, 4)})])
    assert _当てる(monkeypatch, 口2, p2, ["--支給年月", "209901", "--段", "5"]) == 2
    assert 月の行(口2, p2)[0][段[4]] == ""
