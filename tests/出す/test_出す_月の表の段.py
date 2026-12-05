"""実際の処理から月の現在状態を更新し、旧実行履歴と納品証拠を混同しない試験。値は全部作り物。

防ぐ故障: 前の旧日付が空だと全員を止める、回答0件で完了にする、出力だけで照合・納品の証拠にする。
人ごとの入力・勤怠の関所は保持する。現在の10工程は保存済みの対象と根拠を再評価して更新する。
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
    g = d.表を読む(管理, f"'{置.元.月のタブ}'!A1:ZZ")
    [r] = [dict(zip(g[0], r)) for r in g[1:] if r[g[0].index("支給年月")] == 月 and r[g[0].index("回")] == "月"]
    return r


def _月の根拠(d, 根id, 管理) -> dict:
    from drive口 import 置き場 as 住所
    from 月次 import 月の表 as 月口
    p = 住所.会社の置き場(d, 根id, 手.会社)
    return 月口._根拠を読む(_月の行(d, 管理), 口=d, 置き場=p, 支給年月=月, 回="月")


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


def test_空の行から業務の記録が更新され_出力だけでは照合納品完了にならない(monkeypatch, 本物の関所):
    d, 根id, ids, 締める = _空の行の事務所(monkeypatch)
    管理 = ids["管理表"]
    会社 = ["--会社", 手.会社, "--支給年月", 月, "--根", 根id]
    当 = _読む("月次_書く手順を当てる_段の試験", 根 / "月次" / "書く手順を当てる.py")
    戻 = _読む("月次_答えの書き戻しを当てる_段の試験", 根 / "月次" / "答えの書き戻しを当てる.py")
    頁 = _読む("確認ページ_段の試験", 根 / "確認ページ" / "確認ページ.py")

    # 実際に締まった勤怠がない人は、旧日付とは無関係に計算できない。
    code, out = _打つ(出す.main, [*会社, "--回", "給与"])
    assert code == 2 and not out["出した"], out
    assert all(not _月の行(d, 管理)[s] for s in 段)
    assert _月の行(d, 管理)["給与計算"] != "完了"

    # ① 届いた物（全部写し済みでも頼みは出る）
    物 = [{"在り処": "作り物のf1", "元の名": "1月 勤怠.xlsx", "受け取った日": "2027-02-03", "頭": "勤怠_"}]
    名 = 届.写す手順(物, 今ある名=[])["書く手順"][0]["名"]
    手順 = 届.写す手順(物, 今ある名=[名], 支給年月=月)["書く手順"]
    assert [x["する"] for x in 手順] == ["月の表の済んだ日"], 手順
    code, out = _打つ(当.main, [*会社, "--段", "1"], 手順)
    assert code == 0, out
    # 旧②が空でも有効な回答の反映は実行できる。0件の呼出しは送付証拠にならない。
    code, out = _打つ(戻.main, [*会社, "--今日", "2027-02-15"])
    assert code == 0, out
    assert _月の行(d, 管理)["確認事項の送付"] != "完了"
    # ② 確認ページの 段を済ます（問いが 0 の月も）
    code, out = _打つ(当.main, [*会社, "--段", "2"], 頁.段を済ます(月)["書く手順"])
    assert code == 0, out
    # 回答の書き戻し0件という理由だけで現在の完了を補わない。
    code, out = _打つ(戻.main, [*会社, "--今日", "2027-02-15"])
    assert code == 0 and out["管理表更新"] == "完了", out
    # ④ 締め（出す.py --締める）
    締める(d, 根id, ids)
    r = _月の行(d, 管理)
    assert all(r[s] for s in (段[0], 段[1], 段[3])) and not r[段[4]] and not r[段[5]], r
    # 結果保存後に⑤の実行履歴を残す。⑥は出力から補わない。
    code, out = _打つ(出す.main, [*会社, "--回", "給与"])
    assert code == 0 and out["出した"] is True and out["管理表更新"] == "完了", out
    r = _月の行(d, 管理)
    assert len(r[段[4]]) == 8 and not r[段[5]], r
    assert r["給与ソフトとの照合"] != "完了" and r["最終納品"] != "完了", r


def test_締めた人を開いて締め直さなくても4は済み_出口の前の関所が誰も出さず_5を書かない(monkeypatch, 本物の関所):
    """締めを開いた人が 1 人でも居れば出口の前の関所が会社の誰も出さない（部分の出力をしない）。⑤⑥ を書かない。"""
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
    assert code == 2 and out["出した"] is False and [str(n) for n in out["除いた人"]] == ["0002"], out
    r = _月の行(d, 管理)
    assert not r[段[4]] and not r[段[5]], r
    assert r["給与計算"] not in ("完了", "一部完了") and r["最終納品"] != "完了", r


@pytest.mark.parametrize("error", [None, OSError, KeyboardInterrupt])
def test_締め直す実入口は指定した一人だけの勤怠と計算を再処理にする(monkeypatch, 本物の関所, error):
    d, 根id, ids, 締める = _空の行の事務所(monkeypatch)
    締める(d, 根id, ids)
    args = ["--会社", 手.会社, "--支給年月", 月, "--回", "給与", "--根", 根id]
    code, out = _打つ(出す.main, args)
    assert code == 0 and out["出した"], out
    before = _月の根拠(d, 根id, ids["管理表"])["工程"]
    assert before["給与計算"]["完了"] > 1
    if error:
        batch = d.表へまとめて書く

        def 保存後に応答を落とす(sid, 書く, **k):
            result = batch(sid, 書く, **k)
            if sid == ids[2027] and any(置.締めのタブの名() in r for r, _ in 書く):
                raise error("作り物の応答欠落")
            return result

        monkeypatch.setattr(d, "表へまとめて書く", 保存後に応答を落とす)
    code, out = _打つ(出す.main, [*args, "--締め直す", "0002", "--理由", "作り物の勤怠訂正"])
    assert code == (2 if error else 0) and out["締め直した"] == ["0002"], out
    assert out["結果保存"] == "完了" and out["管理表更新"] == "完了"
    if error:
        assert out["保存した変更"]["対象の鍵"] == ["0002"] and not out["全体完了"]
        assert "応答欠落" not in _月の行(d, ids["管理表"])["残件"]
    after = _月の根拠(d, 根id, ids["管理表"])["工程"]
    for stage in ("勤怠集計・確定", "給与計算"):
        assert after[stage]["再処理の人"] == ["0002"], after[stage]
        assert after[stage]["完了"] == before[stage]["完了"] - 1


def test_締め直しの実行記録が未保存でも保存した変更だけで同期し台帳を再度開かない(monkeypatch, 本物の関所):
    from copy import deepcopy
    from drive口 import 置き場 as 住所
    from 月次 import 月の表 as 月口
    d, 根id, ids, 締める = _空の行の事務所(monkeypatch)
    締める(d, 根id, ids)
    p = 住所.会社の置き場(d, 根id, 手.会社)
    args = ["--会社", 手.会社, "--支給年月", 月, "--根", 根id]
    code, out = _打つ(出す.main, [*args, "--回", "給与"])
    assert code == 0, out
    before = _月の根拠(d, 根id, ids["管理表"])["工程"]
    record = 月口._記録を置く
    monkeypatch.setattr(月口, "_記録を置く", lambda *a, **k: (_ for _ in ()).throw(OSError("作り物の記録障害")))
    code, out = _打つ(出す.main, [*args, "--回", "給与", "--締め直す", "0002", "--理由", "作り物の勤怠訂正"])
    assert code == 2 and out["結果保存"] == "完了" and out["管理表更新"] == "未完了", out
    assert "--保存した変更" in out["再開記録が未保存の場合"]
    change = out["保存した変更"]
    assert change["対象の鍵"] == ["0002"] and set(change["保存した行の版"]) == {"0002"}
    closing = deepcopy(d.物[ids[2027]]["タブ"][置.締めのタブの名()])
    code, retry = _打つ(月口.main, ["同期", *args, "--保存した変更"], out)
    assert code == 2 and retry["保存した変更"] == change and "--保存した変更" in retry["再開"]
    assert d.物[ids[2027]]["タブ"][置.締めのタブの名()] == closing
    monkeypatch.setattr(月口, "_記録を置く", record)
    for _ in range(2):
        code, recovered = _打つ(月口.main, ["同期", *args, "--保存した変更"], out)
        assert code == 0 and recovered["管理表更新完了"], recovered
        assert d.物[ids[2027]]["タブ"][置.締めのタブの名()] == closing
        after = _月の根拠(d, 根id, ids["管理表"])["工程"]
        for stage in ("勤怠集計・確定", "給与計算"):
            assert after[stage]["再処理の人"] == ["0002"]
            assert after[stage]["完了"] == before[stage]["完了"] - 1
    # 別の範囲・曖昧な対象・保存行を確認できない通知は、台帳も管理表も書かず拒む。
    unchanged = deepcopy(d.物)
    for patch in ({"顧客ID": "作り物の別の顧客"}, {"支給年月": "202703"}, {"回": "賞与"},
                  {"対象の鍵": ["0002", "0002"]}, {"対象の鍵": [2]},
                  {"工程": ["原本受領"]}, {"保存した行の版": {"0002": "0" * 64}}):
        with pytest.raises(表.拒む):
            月口.保存した変更を照らす(d, p, 月, "月", {**change, **patch})
        assert d.物 == unchanged
    # いったん再締めした後に古い通知を再投入しても、完了済みの新しい締めを失効させない。
    code, closed = _打つ(出す.main, [*args, "--回", "給与", "--締める", "2027-02-21"])
    assert code == 0 and closed["締めた"] == ["0002"], closed
    with pytest.raises(表.拒む, match="開いた最終行"):
        月口.保存した変更を照らす(d, p, 月, "月", out)


def test_勤怠訂正後に締めを呼ぶだけでは旧締めに新指紋を貼らない(monkeypatch, 本物の関所):
    from copy import deepcopy
    from drive口 import 置き場 as 住所
    from 月次 import 月の表 as 月口
    d, 根id, ids, 締める = _空の行の事務所(monkeypatch)
    締める(d, 根id, ids)
    before = _月の根拠(d, 根id, ids["管理表"])["工程"]["勤怠集計・確定"]
    tab = 置.型の口.タブの名(置.型の口.名("台帳"), "確定した勤怠")
    grid = d.物[ids[2027]]["タブ"][tab]
    h = grid[0]
    row = next(r for r in grid[1:] if r[h.index("NO")] == "0002")
    row[h.index("所定の始業")] = "10:00"
    row[h.index("直した訳")] = "読み直し:2027-02-21"
    p = 住所.会社の置き場(d, 根id, 手.会社)
    月口.状態を更新する(d, p, 月, "月")
    assert _月の行(d, ids["管理表"])["勤怠集計・確定"] == "要再処理"
    closing = deepcopy(d.物[ids[2027]]["タブ"][置.締めのタブの名()])
    code, out = _打つ(出す.main, ["--会社", 手.会社, "--支給年月", 月, "--回", "給与", "--根", 根id,
                                 "--締める", "2027-02-21"])
    assert code == 0 and out["締めた"] == [] and "0002" in out["もう締めていた"], out
    assert d.物[ids[2027]]["タブ"][置.締めのタブの名()] == closing
    after_row = _月の行(d, ids["管理表"])
    after = _月の根拠(d, 根id, ids["管理表"])["工程"]["勤怠集計・確定"]
    assert after_row["勤怠集計・確定"] == "要再処理" and after["再処理の人"] == ["0002"]
    assert after["完了の人の版"] == before["完了の人の版"]


@pytest.mark.parametrize("error, 保存数", [(OSError, None), (KeyboardInterrupt, None), (OSError, 1)])
def test_締め保存後の応答欠落は新しく保存された人だけを根拠にする(monkeypatch, 本物の関所, error, 保存数):
    from copy import deepcopy
    from drive口 import 置き場 as 住所
    from 月次 import 月の表 as 月口
    d, 根id, ids, _ = _空の行の事務所(monkeypatch)
    p = 住所.会社の置き場(d, 根id, 手.会社)
    original_hashes = 月口.入力の根拠(d, p, 月, "月")["勤怠の版"]
    batch = d.表へまとめて書く

    def 保存後に応答を落とす(sid, 書く, **k):
        if sid == ids[2027] and any(置.締めのタブの名() in r for r, _ in 書く):
            batch(sid, [(r, v if 保存数 is None else v[:保存数]) for r, v in 書く], **k)
            raise error("作り物の応答欠落")
        return batch(sid, 書く, **k)

    monkeypatch.setattr(d, "表へまとめて書く", 保存後に応答を落とす)
    code, out = _打つ(出す.main, ["--会社", 手.会社, "--支給年月", 月, "--回", "給与", "--根", 根id,
                                 "--締める", "2027-02-20"])
    assert code == 2 and out["締めた"] and out["もう締めていた"] == [], out
    assert out["結果保存"] == ("完了" if 保存数 is None else "一部完了")
    assert "月次/月の表.py 同期" in out["再開"] and not out["全体完了"]
    fact = out["保存した根拠"]["工程"]["勤怠集計・確定"]
    assert set(fact["完了の鍵"]) == set(out["締めた"])
    assert fact["人の版"] == {n: original_hashes[n] for n in out["締めた"]}
    closing = deepcopy(d.物[ids[2027]]["タブ"][置.締めのタブの名()])
    月口.状態を更新する(d, p, 月, "月")
    assert d.物[ids[2027]]["タブ"][置.締めのタブの名()] == closing
    row = _月の行(d, ids["管理表"])
    actual = _月の根拠(d, 根id, ids["管理表"])["工程"]["勤怠集計・確定"]
    assert actual["完了"] == len(out["締めた"])
    if 保存数 is None:
        assert row["勤怠集計・確定"] == "完了" and "応答欠落" not in row["残件"]
    else:
        assert row["勤怠集計・確定"] == "一部完了" and "応答欠落" in row["残件"]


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
def test_締めの実保存だけを新しい実行履歴にし既存締めから補わない(monkeypatch, もう, 止めた人, 締めた):
    from drive口.作り物 import 作り物のDrive
    口 = 作り物のDrive()
    p = _関の試験.会社の置き場(口, [_関の試験.行(d1="20990105", d2="20990106", d3="20990107")])
    p["台帳"] = "作り物の台帳"
    _締めの差し替え(monkeypatch, もう=もう, 止めた人=止めた人)
    code, out = 出す.締める(口, p, "209901", 締めた日="2099-01-20")
    assert code == 0 and out["締めた"] == 締めた and [x["NO"] for x in out["止めた人"]] == list(止めた人), out
    assert out["管理表更新"] == "完了"
    [r] = _関の試験.月の行(口, p)
    assert bool(r[段[3]]) == bool(締めた) and r[段[4]] == "", r
    if not 締めた:
        assert r["勤怠集計・確定"] != "完了"


def test_締めるは台帳へ書けなければ勤怠の締めの済んだ日を書かない(monkeypatch):
    from drive口.作り物 import 作り物のDrive
    口 = 作り物のDrive()
    p = _関の試験.会社の置き場(口, [_関の試験.行(d1="20990105", d2="20990106", d3="20990107")])
    _締めの差し替え(monkeypatch, 足す赤=["作り物の書けない訳"])
    code, out = 出す.締める(口, p, "209901", 締めた日="2099-01-20")
    assert code == 2 and out["結果保存"] == "未完了"
    assert _関の試験.月の行(口, p)[0][段[3]] == ""


@pytest.mark.parametrize("error", [OSError, KeyboardInterrupt])
def test_勤怠は保存済みでも履歴保存が失敗したら未完了と復旧根拠を返す(monkeypatch, error):
    from drive口.作り物 import 作り物のDrive
    from 月次 import 月の表 as 月口
    口 = 作り物のDrive()
    p = _関の試験.会社の置き場(口, [_関の試験.行()])
    p["台帳"] = "作り物の台帳"
    _締めの差し替え(monkeypatch)
    保存 = []
    monkeypatch.setattr(出す, "_台帳へ締めの行を足す", lambda *a, **k: (保存.append(a[-1]), [])[1])
    monkeypatch.setattr(月口, "_記録を置く", lambda *a, **k: (_ for _ in ()).throw(error("作り物の履歴障害")))
    code, out = 出す.締める(口, p, "209901", 締めた日="2099-01-20")
    assert code == 2 and 保存 and out["結果保存"] == "完了" and out["管理表更新"] == "未完了"
    assert not out["全体完了"] and "--保存した根拠" in out["再開記録が未保存の場合"]
    fact = out["保存した根拠"]["工程"]["勤怠集計・確定"]
    assert fact["完了の鍵"] == ["0001", "0002"] and fact["保存済み"]


@pytest.mark.parametrize("回, 書く段", [("月", (段[4],)), ("賞与", (段[4],))])
def test_計算の旧実行日は賞与の勤怠日を作らない(回, 書く段):
    from drive口.作り物 import 作り物のDrive
    口 = 作り物のDrive()
    # 月の既存④は保持する。賞与では④を作らない。
    締め = {"d4": "20990108"} if 回 == "月" else {}
    p = _関の試験.会社の置き場(口, [{**_関の試験.行(d1="20990105", d2="20990106", d3="20990107", **締め), "回": 回}])
    out = 出す.計算の済んだ日を書く(口, p, "209901", 回)
    assert out["済んだ日"] == 段[4] and out["書いた"] >= len(書く段) and "赤" not in out, out
    [r] = _関の試験.月の行(口, p)
    assert all(len(r[s]) == 8 for s in 書く段) and r[段[5]] == "" and (回 == "賞与" or r[段[3]] == "20990108"), r


def test_計算の旧実行日は他の履歴が空でも書けるが現在の完了を推定しない():
    """旧⑤は独立した実行履歴。旧④を補わず現在の給与計算完了とも扱わない。"""
    from drive口.作り物 import 作り物のDrive
    口 = 作り物のDrive()
    p = _関の試験.会社の置き場(口, [_関の試験.行(d1="20990105", d2="20990106", d3="20990107")])
    out = 出す.計算の済んだ日を書く(口, p, "209901", "月")
    assert "赤" not in out, out
    [r] = _関の試験.月の行(口, p)
    assert r[段[3]] == "" and len(r[段[4]]) == 8 and r["給与計算"] == "", r


def _物(名, 人):
    from types import SimpleNamespace
    return SimpleNamespace(物=名, 人=人)


@pytest.mark.parametrize("o, 訳", [
    ({}, "除いた人 が無い"),                                                              # 除く人 の照らしで止まる
    ({"除いた人": [], "取り込み": _物("取り込み", ["0001"])}, "有給休暇管理表が組めていない"),   # 有給の照らしで止まる
    ({"除いた人": [{"NO": "0001"}], "取り込み": _物("取り込み", []),
      "有給休暇管理表": _物("有給休暇管理表", [])}, "全員が締まって計算されるまで出さない"),   # 出口の前の関所で止まる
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
