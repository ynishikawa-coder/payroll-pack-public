"""足りない値のある人は 止まった にし（見当・仮で計算しない＝締めと計算.md §6-2）、その人だけ出さない受け入れの試験。作り物の会社 C1 の値だけ。

⟦鍵:給与計算/足りない時は計算せず問いで止める⟧
人の状態は 確認済 か 止まった の 2 つだけ。止まった人は項目の行を持たず、足りない物を全部 訳 に並べる。
1. 締まっていない人が 1 人: ほかの人は計算して出し、その人は問いを出し、その人だけ出さない。
2. 必ず埋める欄が空の人が 1 人: その人は止まった（項目の行が無い）・足りない欄を訳に並べ、その人だけ出さない。
3. 止まった人が 0: 出す物は今までどおり全員が出る。
4. 止まった人は出す物（出口へ渡す 1 つの口 `_出口へ`）に入らない。ほかの人は待たせない。月も賞与も。
"""
import importlib.util
import sys
from pathlib import Path

import pytest

根 = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(根))
sys.path.insert(0, str(Path(__file__).resolve().parent))
_spec = importlib.util.spec_from_file_location("止まった人は出さない_試験_月次", 根 / "tests" / "月次" / "test_月次.py")
月の試験 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(月の試験)
_spec = importlib.util.spec_from_file_location("止まった人は出さない_試験_賞与", 根 / "tests" / "月次" / "test_賞与の関所.py")
賞与の試験 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(賞与の試験)

import 月次  # noqa: E402

人たち = 月の試験.人たち
出す物 = ("取り込み", "支給控除一覧", "有給休暇管理表")


def _源泉の欄を空に(tabs, NO):
    """源泉.欄 は人の段の計算のルール（社員 は人の事実だけ）＝その人の人の段の行を抜いて欄を空にする。"""
    return {**tabs, "計算のルール": [a for a in tabs["計算のルール"]
                                if not (a["段"] == "人" and a["対象"] == NO and a["項目"] == "源泉.欄")]}


def _欄の訳(名):
    return f"{名}: 「{名}」が無い（必ず埋める欄）"


def _台帳の状態(o) -> dict:
    """計算へ渡った人ごとの 止まった か 確認済（関所で外れた人は 止まった・通った人は 確認済。仮・見当の状態は無い）。"""
    止 = {str(a["NO"]) for a in o["外した人"]}
    計算した = {r.NO for r in o["関所を通った"].行たち} | 止
    return {NO: "止まった" if NO in 止 else "確認済" for NO in 計算した}


def _その人だけ止まり_その人だけ出ない(o, NO, 締まらない=False):
    # 締まらない人は計算へ渡らない。必ず埋める欄が空の人は止まった（見当で計算しない）
    居る = set(人たち) - {NO} if 締まらない else set(人たち)
    状態 = _台帳の状態(o)
    assert set(状態) == 居る, 状態
    if not 締まらない:
        assert 状態[NO] == "止まった"
        # 止まった人は芯が項目の行を出さない（計算の行が 1 つも無い）
        assert not [r for r in o["仮の人の行"] if str(r["NO"]) == NO and r.get("出所", "計算") == "計算"], o["仮の人の行"]
    assert all(状態[n] == "確認済" for n in 居る if n != NO), 状態
    assert "額の目安" not in o and "見当の額" not in o   # 値が足りない時に見込みの額を見せない
    # その人だけが関所で外れ、ほかの人は通って出す物に出る
    # 関所で外した人と締まらず計算へ渡らなかった人を合わせて、その人だけ
    assert {a["NO"] for a in o["外した人"]} | {x["NO"] for x in o["締まっていない人"]} == {NO}
    assert {r.NO for r in o["関所を通った"].行たち} == set(人たち) - {NO}
    出 = 月の試験._出た人(o)
    assert 出["取り込み"] == set(人たち) - {NO} and 出["支給控除一覧"] == set(人たち) - {NO}, 出
    assert any(訳.startswith(f"NO {NO}:") for 訳 in o["待つ訳"]), o["待つ訳"]


def test_1_締まっていない人が1人ならほかの人を計算し_その人は問いを出し_その人だけ出さない(tmp_path):
    tabs, 置き場, 表 = 月の試験._確定の表(tmp_path)
    o = 月の試験._確定から回す(tabs, 置き場, 表, 締まった勤怠=月の試験._締め({"0002": "まだ"}))
    _その人だけ止まり_その人だけ出ない(o, "0002", 締まらない=True)
    assert [x["NO"] for x in o["締まっていない人"]] == ["0002"]
    assert [q["NO"] for q in o["問い"]["締め"]] == ["0002"]   # 問いはまとめて出す


def test_2_必ず埋める欄が空の人が1人ならその人は止まり_足りない欄を訳に並べ_その人だけ出さない(tmp_path):
    tabs, 置き場, 表 = 月の試験._確定の表(tmp_path)
    tabs = _源泉の欄を空に(tabs, "0003")
    o = 月の試験._確定から回す(tabs, 置き場, 表)
    _その人だけ止まり_その人だけ出ない(o, "0003")
    assert o["待つ訳"] == [f"NO 0003: {_欄の訳('源泉.欄')}"]
    (a,) = [a for a in o["外した人"] if str(a["NO"]) == "0003"]   # 足りない欄が外した訳に並ぶ
    assert any("源泉.欄" in str(訳) for 訳 in a["理由"]), a
    assert any(("C1", "0003") in q["人"] and "源泉.欄" in q["何が無いか"] for q in o["問い"]["計算"]), o["問い"]["計算"]


def test_2b_必ず埋める欄が2つ空の人は理由ごとに待つ訳と除いた人の理由へ1行で並ぶ(tmp_path):
    # 理由の字は「・」を含みうる。1 人の理由を「・」で 1 行へ繋ぐと、出口/出す.py の 除く人 が 1 つの理由と読み境が消える
    tabs, 置き場, 表 = 月の試験._確定の表(tmp_path)
    tabs = _源泉の欄を空に(tabs, "0003")
    tabs = {**tabs, "社員": [{**a, "人.区分": ""} if a["NO"] == "0003" else a for a in tabs["社員"]]}
    o = 月の試験._確定から回す(tabs, 置き場, 表)
    訳 = [x for x in o["待つ訳"] if x.startswith("NO 0003:")]
    assert 訳 == [f"NO 0003: {_欄の訳('人.区分')}", f"NO 0003: {_欄の訳('源泉.欄')}"], o["待つ訳"]
    from 出口 import 出す
    (a,) = [a for a in 出す.除く人(o)[0] if a["NO"] == "0003"]
    assert {_欄の訳("人.区分"), _欄の訳("源泉.欄")} <= set(a["理由"]), a
    # 止まった人は項目の行を持たない（見当で計算しない）
    assert not [r for r in o["仮の人の行"] if str(r["NO"]) == "0003" and r.get("出所", "計算") == "計算"], o["仮の人の行"]


def _出口へを見張る(monkeypatch) -> list:
    呼んだ: list = []
    元の出口へ = 月次._出口へ

    def 出口へ(通, *a, **k):
        呼んだ.append({r.NO for r in 通.行たち})
        return 元の出口へ(通, *a, **k)

    monkeypatch.setattr(月次, "_出口へ", 出口へ)
    return 呼んだ


@pytest.mark.parametrize("名", ["締まった勤怠がまだ", "確定した勤怠が無い", "必ず埋める欄が空", "段の解決で止まる"])
def test_4_止まった人は出口へ渡らず_ほかの人は渡る_月(tmp_path, monkeypatch, 名):
    tabs, 置き場, 表 = 月の試験._確定の表(tmp_path)
    引数 = {}
    if 名 == "締まった勤怠がまだ":
        引数["締まった勤怠"] = 月の試験._締め({"0001": "まだ"})
    elif 名 == "確定した勤怠が無い":
        表 = {k: [v[0], *(r for r in v[1:] if r[v[0].index("NO")] != "0002")] for k, v in 表.items()}
    elif 名 == "必ず埋める欄が空":
        tabs = _源泉の欄を空に(tabs, "0001")
    else:
        tabs = {**tabs, "変更の記録": 月の試験.作._標準報酬の古い書き方}
    呼んだ = _出口へを見張る(monkeypatch)
    o = 月の試験._確定から回す(tabs, 置き場, 表, **引数)
    止 = {a["NO"] for a in o["外した人"]} | {x["NO"] for x in o["締まっていない人"]}
    assert 止 and {r.NO for r in o["関所を通った"].行たち} == set(人たち) - 止, 名
    # 出口へ渡す口へは関所を通った人だけが渡る（止まった人は渡らない）
    assert 呼んだ and all(渡 == set(人たち) - 止 for 渡 in 呼んだ), (名, 呼んだ)
    出 = 月の試験._出た人(o)
    assert not 止 & (出["取り込み"] | 出["支給控除一覧"]), (名, 出)


def test_4_止まった人は出口へ渡らず_ほかの人は渡る_賞与(tmp_path, monkeypatch):
    呼んだ = _出口へを見張る(monkeypatch)
    o = 賞与の試験._回す(tmp_path, タブ=賞与の試験.作._タブ(変更の記録=賞与の試験.作._標準報酬の古い書き方))
    止 = {a["NO"] for a in o["外した人"]}
    assert 止 and not 止 & {r.NO for r in o["関所を通った"].行たち}
    assert 呼んだ and all(not 止 & 渡 for 渡 in 呼んだ), 呼んだ
