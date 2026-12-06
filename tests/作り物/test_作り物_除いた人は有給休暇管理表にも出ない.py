"""除いた人（仮が残る人）は 給与の表（取り込み・支給控除一覧）にも有給休暇管理表にも出ない＝出す人の束は 1 つ。値は全部作り物。

防ぐ故障: 月次 が待つ訳に NO を載せた人（出口/出す.py の 除く人 が除く人）のうち、計算の対象でない人（期間の外の人＝在籍するが給与を払わない人など）の
  問いは給与の関所にも有給の関所にも仮として渡らず、その人に有給の値があると有給休暇管理表の行が残った＝出す.py の守り
  「除いた人 NO … の行が 有給休暇管理表 に残る」が会社ごと止めた（exit 2）。今は止まった人だけ除いて残りの人を出す＝
  作る口の段で止まった人をどの表にも載せない事（出した物にも残らない事）をここで見張る。月を回す も 計算の元 も作り物に替えず
  （替えるのは drive口.開く だけ）、出す.py の頭から終わりまで通す。
"""
import importlib.util
import AIの読み  # noqa: E402
import json
import sys
from pathlib import Path

import pytest

根 = Path(__file__).resolve().parents[2]
for p in ("出す", "計算", "集計", "月次"):
    sys.path.insert(0, str(根 / "tests" / p))
import test_出す_置き場 as 置  # noqa: E402

_spec = importlib.util.spec_from_file_location("除いた人_作り物", 根 / "tests" / "初期設定" / "test_初期設定_給与の関所.py")
作 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(作)

from 月次_試験の例 import 例の振り分け, 例の表  # noqa: E402
import 作り物の顧客ID as 顧客  # noqa: E402

手, 出す = 置.手, 置.出す
@pytest.fixture(autouse=True)
def _段の関所は通す(monkeypatch):
    """出す の中身を見る試験（tests/出す/conftest.py と同じ）。関所が止める事は tests/月次/test_段の関所.py が見る。"""
    from 月次 import 段の関所 as 関
    monkeypatch.setattr(関, "入る", lambda *a, **k: None)


払わない = "0003"   # 支払.給与を払わない＝はい・社保に入らない・勤怠の行が無い＝期間の外（給与は計算しない）。在籍するので有給休暇管理表の行は在る


def _会社の値(振り分けたち=(), 外の人の値=None):
    import 月次
    作.C = 手.会社
    C = 作.C
    始め = {"有給の始めの日": "2027-01-31", "有給の始めの残り": "10", "有給の始めの繰越": "0"}
    人 = {NO: {"入社日": "2020-04-01", **始め} for NO in 作.人たち}
    # 勤怠が無い人は有給の取得を数える日が無いよう、有給の始めの日を期間の終わりに置く（有給/ が行を出す）
    人[払わない] |= {"支払.給与を払わない": "はい", "社保.加入": "加入しない", "有給の始めの日": "2027-02-28", **(外の人の値 or {})}
    タブ = 作._タブ(型={"日勤": {"時間.週の所定日数": "5"}}, 人=人)
    簿 = 作._出勤簿()
    簿 = {**簿, "行": [r for r in 簿["行"] if r[0] != 作.人たち[払わない]]}
    読 = 月次.読んだままの勤怠を作る(作.支給月, C, タブ, [AIの読み.原本("Excel出勤簿", 簿)], 置き場=None,
                         確定した勤怠=月次.台帳の形.表にする("確定した勤怠", []))
    台帳 = 月次.台帳の形.勤怠の表たち(確定=True, 勤怠=読["表A"], 勤怠の区間=読["表B"])
    # 締まった勤怠は見出しだけ置き、_回す が 出す.py の締めの口（--締める）で締めた行を書く＝締めた月の語は芯の数えのまま
    締め = [list(月次.勤怠の照らし.締まった勤怠の列)]
    return {"マスタ": タブ,
            "台帳": {**台帳, "読んだままの勤怠": 読["読んだままの勤怠"], "読んだままの勤怠の区間": 読["読んだままの勤怠の区間"],
                     "締まった勤怠": 締め},
            "質問と回答": 例の表(振り分けたち=振り分けたち)}


def _回す(monkeypatch, 会社の値):
    import contextlib
    import io
    import drive口
    d, 根id, _ = 置._事務所(("2027.02支給（1月分）",), 年=2027, 会社の値=会社の値)
    monkeypatch.setattr(drive口, "開く", lambda **_: d)
    取った = {}
    元の = 出す.読んで回す
    def 写す(*a, **k):
        o, 赤 = 元の(*a, **k)
        取った["o"] = o
        return o, 赤
    monkeypatch.setattr(出す, "読んで回す", 写す)
    import 月次
    元の足す = 出す._台帳へ締めの行を足す
    # 締めの口は 書く行 の Decimal（年休の日数 0.0 など）を字にせず台帳へ渡す。作り物の Drive は str で "0.0" と持つ＝数え直しの "0"
    # （値の字）と違って止まる。ここでは台帳の形の字（値の字）に直して書く（本体の直しは PR #662 本文の「残り」）
    monkeypatch.setattr(出す, "_台帳へ締めの行を足す", lambda 口, 置, 頭, 行たち: 元の足す(
        口, 置, 頭, [{k: 月次.台帳の形.値の字(v) for k, v in r.items()} for r in 行たち]))
    with contextlib.redirect_stdout(io.StringIO()):   # 締めの口: 計算の口は締めた月の語だけを読む（期間の外の人は勤怠が無いので締めない）
        assert 出す.main(["--会社", 手.会社, "--支給年月", "202702", "--回", "給与", "--締める", "2027-03-05", "--根", 根id]) == 0
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        code = 出す.main(["--会社", 手.会社, "--支給年月", "202702", "--回", "給与", "--根", 根id])
    return code, json.loads(buf.getvalue()), 取った.get("o")


def _載せた(o):
    return {x.物: set(x.人) for x in 出す.出す物たち(o)}


def test_期間の外の人に問いが残ればその人は止まりどの表にも載らず残りの人は出る(monkeypatch):
    振 = 例の振り分け("Q-作り物-171", 顧客.自社, 対象=払わない, 反映先="マスタ/社員", 何を="基本給", 値="1")
    code, out, o = _回す(monkeypatch, _会社の値([振]))
    assert code == 0 and out["出した"] is True and out["全体完了"] is False, out   # 止まった人だけ除き、残りの人は出す
    assert set(out["除いた人"]) == {払わない}, out
    for 物, 人 in _載せた(o).items():
        assert 払わない not in 人, (物, 人)
    assert _載せた(o)["有給休暇管理表"] == set(作.人たち) - {払わない}


def test_問いの無い期間の外の人は今までどおり有給休暇管理表に出る(monkeypatch):
    """直した所の外が変わらない見張り: 仮の無い期間の外の人は除かない（給与は払わない・有給休暇管理表の行は出す）。"""
    code, out, o = _回す(monkeypatch, _会社の値())
    assert code == 0 and out["出した"] is True and out["除いた人"] == [], out
    assert 払わない in _載せた(o)["有給休暇管理表"]


def test_会社の問いが開いた月は期間の外の人の有給の行も出さない(monkeypatch):
    """会社の止まりは会社の全員が仮＝期間の外の人（有給の行だけ持つ人）も仮。外の人だけの有給休暇管理表を出さない。"""
    振 = 例の振り分け("Q-作り物-172", 顧客.自社, 対象="会社", 反映先="マスタ/社員", 何を="基本給", 値="1")
    code, out, o = _回す(monkeypatch, _会社の値((振,)))
    assert out["出した"] is False and code == 0   # 会社ごとの exit 2 は無い
    assert "出せる人が居ない" in out["残作業"]   # 会社の止まり＝全員が止まる＝出せる人が居ない
    assert all(払わない not in 人 for 人 in _載せた(o).values())


def test_期間の外の人に段の仮が残れば有給休暇管理表にも出さない(monkeypatch):
    """仮が 1 つでも残る人は止まる＝期間の外の人の段の仮（給与は計算しないので読まない）も、有給の行には効きうる＝有給の関所で外す。
    止まった人だけ除き、残りの人は出す。"""
    code, out, o = _回す(monkeypatch, _会社の値(外の人の値={"休日.人の休日": "お盆"}))
    assert code == 0 and out["出した"] is True and out["全体完了"] is False, out   # 止まった人だけ除き、残りの人は出す
    assert set(out["除いた人"]) == {払わない}
    assert all(払わない not in 人 for 人 in _載せた(o).values())
    assert _載せた(o)["有給休暇管理表"] == {"0001", "0002"}
