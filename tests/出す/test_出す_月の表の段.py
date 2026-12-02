"""月の表の段 ①〜⑥ の 済んだ日 を、各段の道具だけで空の行から ⑥ の関所の先まで埋める試験。値は全部作り物。

防ぐ故障: ②③④⑤ の 済んだ日 を書く道具がつながっておらず、月の表の行が ① から先へ進まない＝出す.py（計算）が
  段の関所で必ず止まる（本番の月の表は手で埋めるほか無かった）。
- ②＝確認ページ.py の 段を済ます の頼み・③＝答えの書き戻しを当てる.py・④＝出す.py --締める・⑤＝出す.py の計算の後・⑥＝出す.py の出した後。
- ③④ は その段の仕事を回した事（開いた問い・締めない人が居ても書く）。止まるのは その人だけ（計算へ渡らない・出口へ出ない）。
ここの試験は tests/出す/conftest.py の 関所を通す差し替えを外し、本物の 段の関所 を通る。
"""
import contextlib
import importlib.util
import io
import json
import sys
from pathlib import Path

import pytest

ここ = Path(__file__).resolve().parent
根 = ここ.parents[1]
sys.path.insert(0, str(ここ))
sys.path.insert(0, str(根 / "tests" / "月次"))
import test_出す_頭から終わりまで as 頭  # noqa: E402
import test_出す_置き場 as 置  # noqa: E402

from 月次 import 段の関所 as 関  # noqa: E402
from 月次 import 届いた物 as 届  # noqa: E402
from 管理表 import 管理表 as 表  # noqa: E402

_本物の入る = 関.入る   # conftest の差し替えより前に持つ
手, 出す = 置.手, 置.出す
段 = 表.段たち
月 = "202702"


def _読む(名, p):
    s = importlib.util.spec_from_file_location(名, p)
    m = importlib.util.module_from_spec(s)
    s.loader.exec_module(m)
    return m


@pytest.fixture
def 本物の関所(monkeypatch):
    monkeypatch.setattr(関, "入る", _本物の入る)


def _月の行(d, 管理) -> dict:
    g = d.表を読む(管理, f"'{置.元.月のタブ}'!A1:Z")
    [r] = [dict(zip(g[0], r)) for r in g[1:] if r[g[0].index("支給年月")] == 月 and r[g[0].index("回")] == "月"]
    return r


def _空の行の事務所(monkeypatch):
    """作り物の事務所（締まった勤怠は見出しだけ＝誰も締めていない）で、202702 の月の表の行の段を全部空にする。"""
    import drive口
    値 = 頭._会社の値()
    締める = 値["台帳"].pop("締まった勤怠")   # 締めは試験の中で --締める（本物の関所の ④）を通す
    d, 根id, ids = 置._事務所(("2027.02支給（1月分）",), 年=2027, 会社の値=値)
    monkeypatch.setattr(drive口, "開く", lambda **_: d)
    g = d.物[ids["管理表"]]["タブ"][置.元.月のタブ]
    h = g[0]
    for r in g[1:]:
        if r[h.index("支給年月")] == 月:
            for s in 段:
                r[h.index(s)] = ""
    return d, 根id, ids, 締める


def _打つ(main, argv, 入力=None):
    buf = io.StringIO()
    if 入力 is not None:
        sys.stdin = io.StringIO(json.dumps(入力, ensure_ascii=False))
    try:
        with contextlib.redirect_stdout(buf):
            code = main(argv)
    finally:
        sys.stdin = sys.__stdin__
    return code, json.loads(buf.getvalue())


def test_空の行から各段の道具だけで6の関所を通り計算が回る(monkeypatch, 本物の関所):
    d, 根id, ids, 締める = _空の行の事務所(monkeypatch)
    管理 = ids["管理表"]
    会社 = ["--会社", 手.会社, "--支給年月", 月, "--根", 根id]
    当 = _読む("月次_書く手順を当てる_段の試験", 根 / "月次" / "書く手順を当てる.py")
    戻 = _読む("月次_答えの書き戻しを当てる_段の試験", 根 / "月次" / "答えの書き戻しを当てる.py")
    頁 = _読む("確認ページ_段の試験", 根 / "確認ページ" / "確認ページ.py")

    # 計算は ④ まで済まないと関所で止まる（何も書かない）
    code, out = _打つ(出す.main, [*会社, "--回", "給与"])
    assert code == 2 and not out["出した"], out
    assert all(not _月の行(d, 管理)[s] for s in 段)

    # ① 届いた物（全部写し済みでも頼みは出る）
    物 = [{"在り処": "作り物のf1", "元の名": "1月 勤怠.xlsx", "受け取った日": "2027-02-03", "頭": "勤怠_"}]
    名 = 届.写す手順(物, 今ある名=[])["書く手順"][0]["名"]
    手順 = 届.写す手順(物, 今ある名=[名], 支給年月=月)["書く手順"]
    assert [x["する"] for x in 手順] == ["月の表の済んだ日"], 手順
    code, out = _打つ(当.main, [*会社, "--段", "1"], 手順)
    assert code == 0, out
    # ③ は ② が済むまで止まる
    code, out = _打つ(戻.main, [*会社, "--今日", "2027-02-15"])
    assert code == 2 and "前の段が済んでいない" in out["赤"][0], out
    # ② 確認ページの 段を済ます（問いが 0 の月も）
    code, out = _打つ(当.main, [*会社, "--段", "2"], 頁.段を済ます(月)["書く手順"])
    assert code == 0, out
    # ③ 答えの書き戻し（書く行が 0 でも書く）
    code, out = _打つ(戻.main, [*会社, "--今日", "2027-02-15"])
    assert code == 0 and out["月の表"]["済んだ日"] == 段[2], out
    # ④ 締め（出す.py --締める）
    締める(d, 根id, ids)
    r = _月の行(d, 管理)
    assert all(r[s] for s in 段[:4]) and not r[段[4]] and not r[段[5]], r
    # ⑤⑥ 計算と出す（⑤ は計算の後・⑥ は出した後）
    code, out = _打つ(出す.main, [*会社, "--回", "給与"])
    assert code == 0 and out["出した"] is True and out["計算の月の表"]["済んだ日"] == 段[4], out
    r = _月の行(d, 管理)
    assert all(len(r[s]) == 8 for s in 段) and not r["止まり"], r


def test_締めた人を開いて締め直さなくても4は済み_その人だけ出さず_5は書く(monkeypatch, 本物の関所):
    """④ は締めを回した事。締めない人（開いた）が居ても月は止めず、その人だけが計算へ渡らない（⑤ は書く）。
    ⑥ は除いた人が居るので済まさず 止まり（⑥）に訳を書く（前からの ⑥ の決まり）。"""
    d, 根id, ids, _ = _空の行の事務所(monkeypatch)
    管理 = ids["管理表"]
    g = d.物[管理]["タブ"][置.元.月のタブ]
    for r in g[1:]:
        if r[g[0].index("支給年月")] == 月:
            for s in 段[:3]:
                r[g[0].index(s)] = "20270210"
    頭._締まった勤怠(手.会社, {"0002": "開いた"})(d, 根id, ids)
    assert _月の行(d, 管理)[段[3]]
    code, out = _打つ(出す.main, ["--会社", 手.会社, "--支給年月", 月, "--回", "給与", "--根", 根id])
    assert code == 0 and out["出した"] is True and [str(n) for n in out["除いた人"]] == ["0002"], out
    r = _月の行(d, 管理)
    assert r[段[4]] and not r[段[5]] and r["止まり"] == 段[5], r


# ── 締める・計算の済んだ日を書く の口（読む・回すは作り物）──
_関の試験 = _読む("月次_段の関所_出すの試験の型", 根 / "tests" / "月次" / "test_段の関所.py")


def _締めの差し替え(monkeypatch, *, もう=(), 止めた人=(), 足す赤=()):
    書く行 = [{"NO": n} for n in ("0001", "0002")]
    monkeypatch.setattr(出す, "_版の芯", lambda: "作り物の版")
    monkeypatch.setattr(出す, "読んで回す", lambda *a, **k: (
        {"書く行": 書く行, "止めた人": [{"NO": n, "訳": "作り物の足りない物"} for n in 止めた人],
         "締まった勤怠の見出し": ["NO"] if もう else []}, []))
    monkeypatch.setattr(出す, "_締まった勤怠を読む", lambda *a, **k: [])
    from 月次 import 締めの関所 as 締め
    monkeypatch.setattr(締め, "締まった人", lambda *a, **k: list(もう))
    monkeypatch.setattr(出す, "_台帳へ締めの行を足す", lambda *a, **k: list(足す赤))


@pytest.mark.parametrize("もう, 止めた人, 締めた", [
    (("0001", "0002"), (), []),            # もう全員締めていた（当て直し）
    ((), ("0003",), ["0001", "0002"]),     # 締めない人が居る＝その人だけ止まる
])
def test_締めるはもう締めていても締めない人が居ても勤怠の締めの済んだ日を書く(monkeypatch, もう, 止めた人, 締めた):
    from drive口.作り物 import 作り物のDrive
    口 = 作り物のDrive()
    p = _関の試験.会社の置き場(口, [_関の試験.行(d1="20990105", d2="20990106", d3="20990107")])
    p["台帳"] = "作り物の台帳"
    _締めの差し替え(monkeypatch, もう=もう, 止めた人=止めた人)
    code, out = 出す.締める(口, p, "209901", 締めた日="2099-01-20")
    assert code == 0 and out["締めた"] == 締めた and [x["NO"] for x in out["止めた人"]] == list(止めた人), out
    assert out["月の表"]["済んだ日"] == 段[3]
    [r] = _関の試験.月の行(口, p)
    assert len(r[段[3]]) == 8 and r[段[4]] == "", r


def test_締めるは台帳へ書けなければ勤怠の締めの済んだ日を書かない(monkeypatch):
    from drive口.作り物 import 作り物のDrive
    口 = 作り物のDrive()
    p = _関の試験.会社の置き場(口, [_関の試験.行(d1="20990105", d2="20990106", d3="20990107")])
    _締めの差し替え(monkeypatch, 足す赤=["作り物の書けない訳"])
    code, out = 出す.締める(口, p, "209901", 締めた日="2099-01-20")
    assert code == 2 and "月の表" not in out
    assert _関の試験.月の行(口, p)[0][段[3]] == ""


@pytest.mark.parametrize("回, 書く段", [("月", (段[4],)), ("賞与", (段[3], 段[4]))])
def test_計算の済んだ日を書くは計算を書き_賞与は締めも書く(回, 書く段):
    from drive口.作り物 import 作り物のDrive
    口 = 作り物のDrive()
    # 月は ④勤怠の締め を 締める が先に書く（⑤ は前の段が済んだ行にだけ書ける）・賞与は締めが無いので ④ も書く
    締め = {"d4": "20990108"} if 回 == "月" else {}
    p = _関の試験.会社の置き場(口, [{**_関の試験.行(d1="20990105", d2="20990106", d3="20990107", **締め), "回": 回}])
    out = 出す.計算の済んだ日を書く(口, p, "209901", 回)
    assert out["済んだ日"] == 段[4] and out["書いた"] >= len(書く段) and "赤" not in out, out
    [r] = _関の試験.月の行(口, p)
    assert all(len(r[s]) == 8 for s in 書く段) and r[段[5]] == "" and (回 == "賞与" or r[段[3]] == "20990108"), r


def test_計算の済んだ日を書くは月の締めが空なら5を書かず赤を返す():
    """⑤ は ④ が空の行に書けない（管理表.済んだ日 が拒む）。書けなくても計算は止めない＝赤で返す。"""
    from drive口.作り物 import 作り物のDrive
    口 = 作り物のDrive()
    p = _関の試験.会社の置き場(口, [_関の試験.行(d1="20990105", d2="20990106", d3="20990107")])
    out = 出す.計算の済んだ日を書く(口, p, "209901", "月")
    assert "赤" in out and "前の段が済んでいない" in "".join(out["赤"]), out
    [r] = _関の試験.月の行(口, p)
    assert r[段[3]] == "" and r[段[4]] == "", r


def _物(名, 人):
    from types import SimpleNamespace
    return SimpleNamespace(物=名, 人=人)


@pytest.mark.parametrize("o, 訳", [
    ({}, "除いた人 が無い"),                                                              # 除く人 の照らしで止まる
    ({"除いた人": [], "取り込み": _物("取り込み", ["0001"])}, "有給休暇管理表が組めていない"),   # 有給の照らしで止まる
    ({"除いた人": [{"NO": "0001"}], "取り込み": _物("取り込み", []),
      "有給休暇管理表": _物("有給休暇管理表", [])}, "出す人が残らない"),                     # 出す物の人の照らしで止まる
])
def test_出すは除く人と有給と出す物の人の照らしで止まった月に計算の済んだ日を書かない(o, 訳):
    """⑤ は照らしを通った後だけ書く（止まった月に ⑤ を残さない）。計算は回った（回す は返す）が出す前に止まる月。"""
    from drive口.作り物 import 作り物のDrive
    口 = 作り物のDrive()
    p = _関の試験.会社の置き場(口, [_関の試験.行(d1="20990105", d2="20990106", d3="20990107", d4="20990108")])
    code, out = 出す._出す(口, p, "2099-01", "給与", 回す=lambda *a, **k: (o, []))
    assert code == 2 and 訳 in "".join(out["赤"]) and "計算の月の表" not in out, out
    [r] = _関の試験.月の行(口, p)
    assert r[段[4]] == "" and r[段[5]] == "", r
