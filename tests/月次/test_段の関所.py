"""月次/段の関所.py（月の表の 前の段の 済んだ日 を見て通す・止まり を書く 1 か所）と、書く命令が関所を通る道の試験。値は作り物だけ。

防ぐ故障: 前の段の 済んだ日 が空なのに次の段へ進む／前の形で済み の月を回す（書く）／止まり が 止めた の月を進める／
  別の顧客ID×支給年月×回 の行で通す／止める が 止まり・止まりの訳 を書かない／関所が 済んだ日 を書く／
  書く手順を当てる が関所を通らずに書く・飛ばした月に書く／書く手順を当てる が頼みの無い段（⑤計算）の 済んだ日 を書く／
  前の形で済み を理由なしで外す・記録を残さず外す・外す時に 済んだ日 を書く。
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


def _写し(口):
    return json.dumps(口.物, ensure_ascii=False, sort_keys=True, default=str)


def test_書く手順を当てるは頼みの無い手順を支給年月へ書く時に段が無ければ何も書かない(monkeypatch, capsys):
    口 = 作り物のDrive()
    p = 会社の置き場(口, [行(d1="20990105")])
    前 = _写し(口)
    assert _当てる(monkeypatch, 口, p, ["--支給年月", "209901"]) == 2
    assert "--段" in capsys.readouterr().out
    assert _写し(口) == 前


@pytest.mark.parametrize("足す, 頼み, 訳", [
    # 頼みの段・支給年月・回 で関所を通る＝引数を何も渡さなくても段を飛ばす頼みは止まる（--支給年月 なしでも効く）
    ([], 月.頼み(段[2], "209901", "月"), 関.前の段が済んでいない),
    ([], 月.頼み(段[5], "209901", "月"), 関.前の段が済んでいない),
    ([], 月.頼み(段[1], "209901", "賞与"), 関.行が無い),
    # 引数は頼みの代わりにならない（違えば止める）＝--段 1 で ⑤ の頼みを当てられない
    (["--段", "1"], 月.頼み(段[4], "209901", "月"), "違う"),
    (["--支給年月", "209901", "--段", "3"], 月.頼み(段[1], "209901", "月"), "違う"),
    (["--回", "賞与"], 月.頼み(段[1], "209901", "月"), "違う"),
    (["--支給年月", "209902"], 月.頼み(段[1], "209901", "月"), "違う"),
])
def test_書く手順を当てるは頼みの段で関所を通り_段を飛ばす頼みは何も書かない(monkeypatch, capsys, 足す, 頼み, 訳):
    口 = 作り物のDrive()
    p = 会社の置き場(口, [行(d1="20990105")])
    前 = _写し(口)
    assert _当てる(monkeypatch, 口, p, 足す, [頼み]) == 2
    assert 訳 in capsys.readouterr().out
    assert _写し(口) == 前


def test_書く手順を当てるは段の割れた頼みを1つも当てない(monkeypatch, capsys):
    口 = 作り物のDrive()
    p = 会社の置き場(口, [行(d1="20990105")])
    前 = _写し(口)
    assert _当てる(monkeypatch, 口, p, [], [月.頼み(段[1], "209901", "月"), 月.頼み(段[2], "209901", "月")]) == 2
    assert "割れている" in capsys.readouterr().out
    assert _写し(口) == 前


def test_書く手順を当てるの当てるを直に呼んでも関所を迂回できない():
    """main を通らない呼び手（ほかの命令が 当てる を import して呼ぶ）も、頼みの段で関所を通る。"""
    口 = 作り物のDrive()
    p = 会社の置き場(口, [行(d1="20990105")])
    前 = _写し(口)
    code, out = _当てる口().当てる(口, p, {"書く手順": [月.頼み(段[3], "209901", "月")]})
    assert code == 2 and 関.前の段が済んでいない in "".join(out["赤"]) and out["当てた"] == []
    assert _写し(口) == 前


def test_書く手順を当てるは前の形で済みの月の頼みを飛ばして3で終わり何も書かない(monkeypatch, capsys):
    口 = 作り物のDrive()
    p = 会社の置き場(口, [行(止まり=表.前の形で済み)])
    前 = _写し(口)
    assert _当てる(monkeypatch, 口, p, [], [月.頼み(段[1], "209901", "月")]) == 3
    assert "飛ばした" in json.loads(capsys.readouterr().out)
    assert _写し(口) == 前


def test_書く手順を当てるは支給年月も段も無しで頼みの段の済んだ日を書く(monkeypatch, capsys):
    口 = 作り物のDrive()
    p = 会社の置き場(口, [行(d1="20990105")])
    assert _当てる(monkeypatch, 口, p, [], [月.頼み(段[1], "209901", "月")]) == 0, capsys.readouterr().out
    [r] = 月の行(口, p)
    assert r[段[0]] == "20990105" and len(r[段[1]]) == 8 and r[段[2]] == ""


@pytest.mark.parametrize("n", [3, 4, 5, 6])
def test_済んだ日を書く1か所は前の段が空なら拒む(n):
    """関所を通らない呼び手（月の表.済んだ日を書く を直に呼ぶ）も段を飛ばせない＝管理表.済んだ日 が拒む。"""
    口 = 作り物のDrive()
    p = 会社の置き場(口, [行(d1="20990105")])
    前 = _写し(口)
    with pytest.raises(表.拒む, match=関.前の段が済んでいない):
        月.済んだ日を書く(口, p, "209901", "月", 段[n - 1])
    assert _写し(口) == 前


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


def test_書く手順を当てるは段5を当てても計算の済んだ日を書かない(monkeypatch, capsys):
    """⑤計算 の 済んだ日 を書くのは 出口/出す.py（計算の後）だけ＝書く手順を当てる は頼みの無い段の済んだ日を書かない。"""
    口 = 作り物のDrive()
    p = 会社の置き場(口, [行(**{f"d{i}": "20990105" for i in range(1, 5)})])
    assert _当てる(monkeypatch, 口, p, ["--支給年月", "209901", "--段", "5"]) == 0, capsys.readouterr().out
    [r] = 月の行(口, p)
    assert r[段[4]] == "" and r[段[5]] == ""


# ── 前の形を外す（前の形で済み の行を、理由と 9_履歴 の記録つきで外す 1 か所）──
def _履歴(口, 根id):
    from 初期設定 import 型の口
    親 = 口.名で引く(根id, 型の口.名("履歴"))
    return [] if not 親 else [(c["name"], json.loads(口.ファイルを読む(c["id"]))) for c in 口.子を並べる(親["id"])]


@pytest.mark.parametrize("理由", ["", "  ", None])
def test_前の形を外すは理由が空なら拒み_何も書かない(理由):
    口 = 作り物のDrive()
    p = 会社の置き場(口, [行(止まり=表.前の形で済み, 止まりの訳="作り物の移し")])
    前 = json.dumps(口.物, ensure_ascii=False, sort_keys=True, default=str)
    with pytest.raises(関.止めた, match="理由"):
        関.前の形を外す(口, p, "209901", "月", 理由, 根id=p["給与計算"])
    assert json.dumps(口.物, ensure_ascii=False, sort_keys=True, default=str) == 前


def test_前の形を外すは外せた後に9_履歴へ誰いつ理由前の値を置き_済んだ日は書かない():
    from datetime import datetime
    from zoneinfo import ZoneInfo
    口 = 作り物のDrive()
    p = 会社の置き場(口, [行(d1="20990105", 止まり=表.前の形で済み, 止まりの訳="作り物の移し")])
    今 = datetime(2099, 1, 20, 9, 30, 0, tzinfo=ZoneInfo("Asia/Tokyo"))
    out = 関.前の形を外す(口, p, "209901", "月", "作り物の決定の行 D-0001", 根id=p["給与計算"], 今=今)
    assert out["書いた"] >= 1
    [r] = 月の行(口, p)
    assert (r["止まり"], r["止まりの訳"]) == ("", "")
    assert [r[s] for s in 段] == ["20990105", "", "", "", "", ""]
    [(名, 記録)] = _履歴(口, p["給与計算"])
    assert 名 == out["記録"] == f"前の形を外す_{顧客ID}_209901_月_2099-01-20_093000.json"
    assert 記録["理由"] == "作り物の決定の行 D-0001" and 記録["いつ"].startswith("2099-01-20T09:30:00")
    assert 記録["誰"]["命令"] == "月次/段の関所.py 前の形を外す"
    assert 記録["前の値"]["止まり"] == 表.前の形で済み and 記録["前の値"]["止まりの訳"] == "作り物の移し"
    assert 記録["前の値"][段[0]] == "20990105"
    # 外した月は毎月の流れどおり関所を通る（② は ① が済んでいるので通る・③ は止まる）
    assert 関.入る(口, p, "209901", "月", 2)
    with pytest.raises(関.止めた, match=関.前の段が済んでいない):
        関.入る(口, p, "209901", "月", 3)


@pytest.mark.parametrize("行たち", [[], [行(d1="20990105")], [行(止まり=表.止めた, 止まりの訳="作り物")]])
def test_前の形を外すは前の形で済みでない行と無い行を拒み_記録も置かない(行たち):
    口 = 作り物のDrive()
    p = 会社の置き場(口, 行たち)
    前 = 月の行(口, p)
    with pytest.raises(関.止めた):
        関.前の形を外す(口, p, "209901", "月", "作り物の決定", 根id=p["給与計算"])
    assert 月の行(口, p) == 前 and _履歴(口, p["給与計算"]) == []


def test_前の形を外すの命令は理由が空なら2で何も書かず_理由が在れば0(monkeypatch, capsys):
    import drive口.置き場 as 置
    口 = 作り物のDrive()
    p = 会社の置き場(口, [行(止まり=表.前の形で済み)])
    monkeypatch.setenv(関.drive口.根の変数名の既定, p["給与計算"])
    monkeypatch.setattr(関.drive口, "開く", lambda **kw: 口)
    monkeypatch.setattr(置, "会社の置き場", lambda 口_, 根_, 会社_: p)
    基 = ["--会社", 顧客ID, "--支給年月", "209901", "--回", "月"]
    assert 関.main(["前の形を外す", *基]) == 2
    assert "理由" in capsys.readouterr().out
    assert 月の行(口, p)[0]["止まり"] == 表.前の形で済み
    assert 関.main(["前の形を外す", "--理由", "作り物の決定", *基]) == 0, capsys.readouterr().out
    assert 月の行(口, p)[0]["止まり"] == "" and len(_履歴(口, p["給与計算"])) == 1


def test_前の形を外すは外しに失敗したら9_履歴に記録を残さない(monkeypatch):
    """記録は外せた後にだけ置く（外していない事の記録を残さない）。"""
    口 = 作り物のDrive()
    p = 会社の置き場(口, [行(止まり=表.前の形で済み, 止まりの訳="作り物の移し")])
    前 = 月の行(口, p)

    def 落ちる(*a, **k):
        raise RuntimeError("作り物の書けない訳")
    monkeypatch.setattr(月, "前の形を外す", 落ちる)
    with pytest.raises(RuntimeError, match="作り物の書けない訳"):
        関.前の形を外す(口, p, "209901", "月", "作り物の決定", 根id=p["給与計算"])
    assert 月の行(口, p) == 前 and _履歴(口, p["給与計算"]) == []


def test_前の形を外すは外せた後に記録を置けなければ止めて置く記録を返す(monkeypatch):
    口 = 作り物のDrive()
    p = 会社の置き場(口, [行(止まり=表.前の形で済み, 止まりの訳="作り物の移し")])

    def 落ちる(*a, **k):
        raise RuntimeError("作り物の置けない訳")
    monkeypatch.setattr(口, "ファイルを置く", 落ちる)
    with pytest.raises(関.止めた, match="置けなかった.*作り物の決定"):
        関.前の形を外す(口, p, "209901", "月", "作り物の決定", 根id=p["給与計算"])
    assert 月の行(口, p)[0]["止まり"] == ""
