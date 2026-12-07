"""前の答えを照らす口（qa-prior/1）の試験。表・原本URL・対象はすべて作り物。

防ぐ故障: 原本・確認範囲・実振り分けが一致する既答を再質問する／本文類似や受領順だけで未回答を閉じる。
部分回答・訂正元不明・別の人・別月は閉じない。読めない入力を黙って checked にせず、CLI の保護も保つ。
"""
import contextlib
import io
import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

根 = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(根 / "確認ページ"))
import 前の答え as P  # noqa: E402
sys.path.insert(0, str(根))
from 初期設定 import 質問と回答 as qa  # noqa: E402

会社 = "作り物の会社"
別会社 = "別の作り物の会社"


def 範囲(項目, 対象="会社", *, 単位="支給月", 開始="2099-01"):
    return [{"段": "会社" if 対象 == "会社" else "人", "対象": 対象, "項目": 項目,
             "適用": {"単位": 単位, **({"開始": 開始} if 開始 else {})}}]


休憩 = 範囲("時間.休憩の表")
通勤 = 範囲("委託.通勤日額", "1")
端数 = 範囲("端数.時間給の丸め")
支給日 = 範囲("支払.支給日")
退勤二郎 = 範囲("退勤の時刻", "2", 単位="日付", 開始="2099-01-05")


def 記録(鍵, 文, 確認範囲, 回答="", *, 値=None, 社=会社, 仕事="締め", 月="2099-01", 月ごと="毎月", 原本=None, 訂正元=None):
    """原本と意味を別々に明示する。値がある時だけ、最初の対象・項目に実振り分けを作る。"""
    return {"鍵": 鍵, "社": 社, "文": 文, "範囲": 確認範囲, "回答": 回答, "値": 値, "仕事": 仕事,
            "月": 月, "月ごと": 月ごと, "原本": f"https://example.invalid/received/{鍵}" if 原本 is None else 原本,
            "訂正元": 訂正元 or []}


ROWS = [
    記録("Q1", "休憩は退勤の時刻の境で引きますか", 休憩, "はい 境で引く", 値="退勤12:45超45分（12:00〜）"),
    記録("Q2", "作り物 一郎さんの通勤手当はいくらですか", 通勤, "分からない", 仕事="計算"),
    記録("Q3", "端数は切り捨てますか", 端数, "出し直し→ Q4", 仕事="計算"),
    記録("Q5", "賞与の支給日はいつですか", 支給日, "7 月 10 日", 値="10", 社=別会社, 仕事="計算"),
]


def 格子たち(行たち, 取り下げ=()):
    """作り物の明示した記録 → 正規 3 タブ。原文から値や範囲を推測しない。"""
    問, 答, 振 = [qa.見出し("問い")], [qa.見出し("答え")], [qa.見出し("振り分け")]
    for r in 行たち:
        鍵 = r["鍵"]
        状態 = qa.取り下げ if 鍵 in 取り下げ else (qa.答えた if r["回答"] else qa.聞いている)
        q = qa.問い(鍵, r["社"], r["月"], "2099-01-05", r["文"], f"https://example.invalid/question/{鍵}", 状態,
                   仕事=r["仕事"], 月ごと=r["月ごと"], 確認範囲=qa.確認範囲の字(r["範囲"]))
        問.append(qa._行の値("問い", q))
        if r["回答"]:
            a = qa.答え(鍵, r["回答"], "2099-01-06", r["原本"], 訂正元=qa.訂正元の字(r["訂正元"]))
            答.append(qa._行の値("答え", a))
        if r["値"] is not None:
            s = r["範囲"][0]
            先 = "確定した勤怠の日" if s["適用"]["単位"] == "日付" else r["仕事"] + "のルール"
            f = qa.振り分け(鍵, r["社"], s["対象"], 先, s["項目"], r["値"], 反映済み=True,
                          反映した日="2099-01-07", 原本リンク=r["原本"])
            振.append(qa._行の値("振り分け", f))
    return {qa.Driveのタブ("問い"): 問, qa.Driveのタブ("答え"): 答, qa.Driveのタブ("振り分け"): 振}


def rows(extra=()):
    return P.表の行たち(qa.読む(格子たち([*ROWS, *extra])))


def 問う(鍵, 文, 確認範囲, *, 社=会社, 仕事="締め"):
    return {"key": 鍵, "question": 文, "確認範囲": 確認範囲, "顧客ID": 社, "仕事": 仕事}


def test_同じ鍵の答え済みは止める():
    res = P.照らす([{"key": P.鍵("Q1"), "question": "何か"}], rows())
    assert P.鍵("Q1") in res["answered"]
    assert "確認範囲と回答原本が一致" in res["answered"]["Q1"]


def test_鍵を替えても同じ対象と項目と期間なら止める():
    new = 記録("Q6", "お昼の休み時間の扱いを教えてください", 休憩)
    res = P.照らす([{"key": P.鍵("Q6"), "question": new["文"]}], rows([new]))
    assert P.鍵("Q6") in res["answered"]


def test_言い回しだけ変えた問いは照らしたことにせず内部へ差し戻す():
    with pytest.raises(ValueError, match="構造化記録がない"):
        P.照らす([{"key": "L1", "question": "休憩は退勤の時刻の境で引きますか？"}], rows())
    # 同じ文でも範囲と会社が明示されれば、本文類似ではなく構造化根拠で止まる。
    res = P.照らす([問う("L1", "休憩は退勤の時刻の境で引きますか？", 休憩)], rows())
    assert "L1" in res["answered"]


def test_分からないと出し直しは答え済みに数えない():
    qs = [{"key": P.鍵("Q2"), "question": ROWS[1]["文"]}, {"key": P.鍵("Q3"), "question": ROWS[2]["文"]}]
    res = P.照らす(qs, rows())
    assert res["answered"] == {} and set(res["checked"]) == {q["key"] for q in qs}
    assert set(res["詰め直し"]) == {"Q2", "Q3"}


def test_聞き直しは本文でなく訂正元の不備を残す():
    new = 記録("Q7", "休憩は退勤の時刻の境で引きますか（聞き直し: Q1・規則が変わった）", 休憩,
             "規則を変更する。詳細は確認中", 訂正元=[{"問いの鍵": "Q1", "原本リンク": "", "範囲": 休憩}])
    qs = [{"key": "Q7", "question": "休憩は退勤の時刻の境で引きますか"}]
    res = P.照らす(qs, rows([new]))
    assert res["answered"] == {} and "訂正元" in res["checked"]["Q7"]
    # 本文の「聞き直し」だけで旧回答を無効にしない。新たな受領や訂正関係がなければ既答は生きる。
    new = {**new, "回答": "", "訂正元": []}
    assert "Q7" in P.照らす(qs, rows([new]))["answered"]


def test_取り下げた問いは根拠を残しても採用しない():
    行 = P.表の行たち(qa.読む(格子たち(ROWS, 取り下げ={"Q1"})))
    assert any(r["問いの番号"] == "Q1" and r["状態"] == qa.取り下げ for r in 行)
    assert P.照らす([問う("L1", ROWS[0]["文"], 休憩)], 行)["answered"] == {}
    with pytest.raises(ValueError, match="取り下げた問い"):
        P.照らす([{"key": "Q1", "question": ROWS[0]["文"]}], 行)


def test_会社を渡せばほかの会社の答えでは止めない():
    q = [問う("L1", "賞与の支給日はいつですか", 支給日, 社=別会社, 仕事="計算")]
    assert "L1" in P.照らす(q, rows())["answered"]
    assert P.照らす(q, rows(), 会社)["answered"] == {}


def _表(tmp_path, 中身):
    t = tmp_path / "rows.json"
    t.write_text(json.dumps(中身, ensure_ascii=False), encoding="utf-8")
    return str(t)


def test_文面だけのCLIは未確認をcheckedにせず内部へ差し戻す(tmp_path, capsys):
    t = _表(tmp_path, 格子たち(ROWS))
    q = tmp_path / "q.txt"
    q.write_text("休憩は退勤の時刻の境で引きますか\n残業の上限はありますか\n", encoding="utf-8")
    assert P.main(["--rows", t, "--questions", str(q)]) == 2
    out = capsys.readouterr()
    assert out.out == "" and "構造化記録がない" in out.err and "再質問" in out.err
    q.write_text("残業の上限はありますか\n", encoding="utf-8")
    assert P.main(["--rows", t, "--questions", str(q)]) == 2
    assert capsys.readouterr().out == ""


def test_照らせない時は何も出さず_exit_2(tmp_path, monkeypatch, capsys):
    monkeypatch.delenv("PAYROLL_QA_ROWS", raising=False)
    入 = json.dumps({"format": "qa-prior/1", "questions": [{"key": "a", "question": "x"}]})
    assert P.main([], stdin=io.StringIO(入)) == 2
    assert P.main(["--rows", str(tmp_path / "無い.json")], stdin=io.StringIO(入)) == 2
    t = _表(tmp_path, {qa.Driveのタブ("答え"): 格子たち(ROWS)[qa.Driveのタブ("答え")]})
    assert P.main(["--rows", t], stdin=io.StringIO(入)) == 2
    t = _表(tmp_path, 格子たち(ROWS))
    for 悪い in ("{", json.dumps({"format": "qa-prior/0", "questions": []}), json.dumps({"format": "qa-prior/1"}),
               json.dumps({"format": "qa-prior/1", "questions": [{"question": "鍵が無い"}]})):
        assert P.main(["--rows", t], stdin=io.StringIO(悪い)) == 2, 悪い
    assert capsys.readouterr().out == ""


def test_表に無い会社を渡したら照らせないで_exit_2(tmp_path, monkeypatch, capsys):
    monkeypatch.delenv("PAYROLL_QA_COMPANY", raising=False)
    入 = json.dumps({"format": "qa-prior/1", "questions": [{"key": "Q1", "question": ROWS[0]["文"]}]})
    t = _表(tmp_path, 格子たち(ROWS))
    for 名 in ("作り物", "作り物の会杜"):
        assert P.main(["--rows", t, "--company", 名], stdin=io.StringIO(入)) == 2, 名
    assert capsys.readouterr().out == ""
    monkeypatch.setenv("PAYROLL_QA_COMPANY", "作り物")
    assert P.main(["--rows", t], stdin=io.StringIO(入)) == 2
    monkeypatch.delenv("PAYROLL_QA_COMPANY")
    assert P.main(["--rows", t, "--company", 会社], stdin=io.StringIO(入)) == 0
    assert json.loads(capsys.readouterr().out)["answered"]
    assert P.main(["--rows", t], stdin=io.StringIO(入)) == 0
    capsys.readouterr()
    空 = _表(tmp_path, 格子たち([{**r, "社": ""} for r in ROWS]))
    assert P.main(["--rows", 空, "--company", "新しい会社"], stdin=io.StringIO(入)) == 0


def test_値の表の命令が_qa_prior_1_を受けて_answered_と_checked_を返す(tmp_path):
    cmd = json.loads((根 / "config" / "skill-values.json").read_text(encoding="utf-8"))["docs-kit"]["qa-html"]["prior_check_cmd"]
    入 = {"format": "qa-prior/1", "questions": [
        {"key": "Q1", "label": "", "question": "休憩の境", "about": [], "known": [], "group": "", "kind": ""},
        {"key": "Q2", "label": "", "question": ROWS[1]["文"], "about": [], "known": [], "group": "", "kind": ""}]}
    env = {**os.environ, "PAYROLL_QA_ROWS": _表(tmp_path, 格子たち(ROWS)), "PAYROLL_QA_COMPANY": 会社,
           "PAYROLL_PACK_DIR": str(tmp_path / "無いパックの場所")}
    r = subprocess.run(cmd, shell=True, cwd=根, input=json.dumps(入, ensure_ascii=False), text=True,
                       capture_output=True, env=env, timeout=60)
    assert r.returncode == 0, r.stderr
    out = json.loads(r.stdout)
    assert set(out["answered"]) == {"Q1"} and set(out["checked"]) == {"Q2"}
    # 配布側が渡す鍵に対応する構造化記録がなければ、既答の再問を通す checked を出さない。
    入["questions"][1]["key"] = "未登録の鍵"
    r = subprocess.run(cmd, shell=True, cwd=根, input=json.dumps(入, ensure_ascii=False), text=True,
                       capture_output=True, env=env, timeout=60)
    assert r.returncode == 2 and r.stdout == "" and "構造化記録がない" in r.stderr
    env.pop("PAYROLL_QA_ROWS")
    r = subprocess.run(cmd, shell=True, cwd=根, input=json.dumps(入), text=True, capture_output=True, env=env, timeout=60)
    assert r.returncode == 2 and r.stdout == ""


def test_値の表に給与の印():
    assert json.loads((根 / "config" / "skill-values.json").read_text(encoding="utf-8"))["印"] == "給与のパック"


未決の行 = [
    記録("Q8", "作り物 二郎さんの 1 月 5 日の退勤の時刻は何時ですか", 退勤二郎, "不明"),
    記録("Q9", "作り物 二郎さんの 1 月 5 日の退勤の時刻は何時ですか？", 退勤二郎, "確かめます"),
]


def test_不明と確かめるは答え済みに数えず詰め直しの回目を数える():
    q = [問う("L1", 未決の行[0]["文"], 退勤二郎)]
    res = P.照らす(q, rows(未決の行))
    assert res["answered"] == {}
    詰 = res["詰め直し"]["L1"]
    assert 詰["回目"] == 3 and set(詰["前の問い"]) == {"Q8", "Q9"}
    assert 詰["前の答え"] == ["不明", "確かめます"] and "詰め直し 3 回目" in res["checked"]["L1"]
    assert P.決まり切らない("不明") and P.決まり切らない("確かめます") and not P.決まり切らない("はい 境で引く")


def test_同じ前の問いの詰め直しは1つにまとめる():
    q = [問う("L1", 未決の行[0]["文"], 退勤二郎), 問う("L2", "同じ対象日の退勤を確認してください", 退勤二郎)]
    res = P.照らす(q, rows(未決の行))
    assert set(res["詰め直し"]) == {"L1"} and "L1 に 1 つにまとめる" in res["answered"]["L2"]


def _走らせる(tmp_path, 中身):
    入 = json.dumps({"format": "qa-prior/1", "questions": [{"key": "Q2", "question": ROWS[1]["文"]}]})
    return P.main(["--rows", _表(tmp_path, 中身)], stdin=io.StringIO(入))


def test_前の1枚の表は訳を名指しして止める(tmp_path, monkeypatch, capsys):
    monkeypatch.delenv("PAYROLL_QA_COMPANY", raising=False)
    前の頭 = ["問いの番号", "会社", "対象", "質問", "回答", "反映先", "答えで変わる項目と人", "理由"]
    前の行 = ["Q209901-01", 会社, "会社", "休憩は", "はい", "", "", ""]
    for 中身, 訳 in (({"values": [前の頭, 前の行]}, "get_values の形"),
                    ({"質問": [前の頭, 前の行]}, "問い のタブ（1_問い）が無い")):
        assert _走らせる(tmp_path, 中身) == 2, 訳
        out = capsys.readouterr()
        assert out.out == "" and 訳 in out.err, out.err
    assert _走らせる(tmp_path, 格子たち([*ROWS, *未決の行])) == 0
    assert _走らせる(tmp_path, {**格子たち(ROWS), "質問": []}) == 0


def test_頭でない所の決まり切らない答えも答え済みに数えない():
    for a in ("まだ分からない", "今は不明です", "社内で確認中", "ＮＧ：分からない"):
        assert P.決まり切らない(a), a
    assert not P.決まり切らない("18:00 で数える")
    s = 範囲("退勤の時刻", "3", 単位="日付", 開始="2099-01-06")
    r = 記録("Q10", "作り物 三郎さんの 1 月 6 日の退勤の時刻は何時ですか", s, "まだ分からない")
    res = P.照らす([問う("L1", r["文"], s)], rows([r]))
    assert res["answered"] == {} and "L1" in res["詰め直し"]


def test_別の人の同じ言い回しの問いは答え済みにしない():
    s = 範囲("退勤の時刻", "4", 単位="日付", 開始="2099-01-07")
    r = 記録("Q11", "作り物 四郎さんの 1 月 7 日の退勤の時刻は何時ですか", s, "18:00", 値="18:00")
    別の人 = 範囲("退勤の時刻", "5", 単位="日付", 開始="2099-01-07")
    res = P.照らす([問う("L1", "作り物 五郎さんの 1 月 7 日の退勤の時刻は何時ですか", 別の人)], rows([r]))
    assert res["answered"] == {}
    res = P.照らす([問う("L1", "作り物 四郎さんの 1 月 7 日の退勤の時刻は何時でしたか", s)], rows([r]))
    assert "L1" in res["answered"]


def test_前の月の答えは今の月の問いを閉じない(tmp_path):
    格子 = 格子たち(ROWS)
    行 = P.表の行たち(qa.読む(格子))
    qs = [{"key": "Q1", "question": ROWS[0]["文"]}, 問う("L1", ROWS[0]["文"] + "？", 休憩)]
    assert set(P.照らす(qs, 行, 会社, "2099-01")["answered"]) == {"Q1", "L1"}
    今 = P.照らす(qs, 行, 会社, "2099-02")
    assert 今["answered"] == {} and set(今["checked"]) == {"Q1", "L1"}
    # H の「一度」だけでは期間の意味を変えない。原本で継続と確認した範囲を明示した時に月をまたぐ。
    一度 = [{**r, "月ごと": "一度"} for r in ROWS]
    assert P.照らす(qs[:1], P.表の行たち(qa.読む(格子たち(一度))), 会社, "2099-02")["answered"] == {}
    一度[0] = {**一度[0], "範囲": 範囲("時間.休憩の表", 単位="継続", 開始="2099-01")}
    assert "Q1" in P.照らす(qs[:1], P.表の行たち(qa.読む(格子たち(一度))), 会社, "2099-02")["answered"]
    別月 = 記録("Q20", "残業の上限はありますか", 範囲("時間.打刻の丸めの単位", 開始="2099-02"), 月="2099-02")
    path = _表(tmp_path, 格子たち([*ROWS, 別月]))
    入 = json.dumps({"format": "qa-prior/1", "questions": qs})
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        assert P.main(["--rows", path, "--company", 会社, "--month", "2099-02"], io.StringIO(入)) == 0
    assert json.loads(out.getvalue())["answered"] == {}
    assert P.main(["--rows", path, "--company", 会社], io.StringIO(入)) == 2


def test_部分回答は確定した項目だけ採用し残りの範囲を閉じない():
    丸め = 範囲("時間.打刻の丸めの単位")
    両方 = [*休憩, *丸め]
    r = 記録("Q30", "休憩と打刻の丸めを確認してください", 両方, "休憩は境で引く。丸めは確認中", 値="退勤12:45超45分（12:00〜）")
    行 = P.表の行たち(qa.読む(格子たち([r])))
    res = P.照らす([問う("L1", r["文"], 両方)], 行)
    assert res["answered"] == {} and "未充足" in res["checked"]["L1"]
    assert res["詰め直し"]["L1"]["確認範囲"] == qa.確認範囲を読む(丸め)
    assert "L1" in P.照らす([問う("L1", "休憩の既答のみ", 休憩)], 行)["answered"]


def test_反映しない確定回答も同じ範囲の再質問を止める():
    scope = 範囲("その月だけの物")
    scope[0]["対象箇所"] = "作り物の今月の確認一覧"
    q = qa.問い("Q確認", 会社, "2099-01", "", "今月の一覧を確認してください", "", qa.答えた,
               仕事="計算", 確認範囲=qa.確認範囲の字(scope))
    a = qa.答え(q.鍵, "読んだとおり", "2099-01-06", "https://example.invalid/received/confirmed")
    f = qa.振り分け(q.鍵, 会社, "会社", qa.反映しない, "その月だけの物", "読んだとおり",
                 原本リンク=a.原本リンク, 適用する確認範囲=q.確認範囲)
    t = qa.表([q], [a], [f])
    current = 問う("L確認", q.文, scope, 仕事="計算")
    assert "L確認" in P.照らす([current], P.表の行たち(t), 会社, "2099-01")["answered"]
    assert P.照らす([current], P.表の行たち(t), 会社, "2099-02")["answered"] == {}
    current["確認範囲"] = [{**scope[0], "対象箇所": "作り物の変更後の一覧"}]
    assert P.照らす([current], P.表の行たち(t), 会社, "2099-01")["answered"] == {}


def test_同じ問いの複数原本は行順によらず同じ一つを選ぶ():
    a = 記録("Q31", "支給日を確認してください", 支給日, "10 日", 値="10", 仕事="計算", 原本="https://example.invalid/received/first")
    b = {**a, "回答": "20 日", "値": "20", "原本": "https://example.invalid/received/second"}
    格子 = 格子たち([a])
    別 = 格子たち([b])
    for 役 in ("答え", "振り分け"):
        格子[qa.Driveのタブ(役)].extend(別[qa.Driveのタブ(役)][1:])
    結果 = []
    for 逆 in (False, True):
        g = {k: [v[0], *(reversed(v[1:]) if 逆 else v[1:])] for k, v in 格子.items()}
        行 = P.表の行たち(qa.読む(g))
        assert len([x for x in 行 if x.get("_答えの記録")]) == 2
        res = P.照らす([問う("L1", a["文"], 支給日, 仕事="計算")], 行)
        assert set(res["answered"]) == {"L1"} and res["checked"] == {}
        結果.append(res["answered"])
    assert 結果[0] == 結果[1]


def test_答え済みの行は字を読まず_選択肢の表に当たる答えだけを数える():
    """手書きの「はい 境で引く」・日付の手書き・分からない・出し直しは、どれもコードが決まったと読まない（前1/前2/前5 の止まり）。"""
    記 = P.前の答えを渡す(rows())
    assert P.答え済みの行(rows()) == {}
    assert {no: [s["理由"] for s in r["止まり"]] for no, r in 記.items()} == {
        "Q1": ["前1"], "Q2": ["前2"], "Q3": ["前5"], "Q5": ["前1"]}
    選 = [{**r, "選択肢": [{"見出し": "境で引く"}]} if r["問いの番号"] == "Q1" else r for r in rows()]
    選 = [{**r, "回答": "境で引く ／ 受付: R0001"} if r["問いの番号"] == "Q1" else r for r in 選]
    assert set(P.答え済みの行(選)) == {"Q1"}
    assert P.前の答えを渡す(選)["Q1"]["止まり"] == []


def test_止まりは確認範囲の人と項目と日を持つ():
    s = P.前の答えを渡す(rows())["Q2"]["止まり"]
    assert s == [{"人": "1", "項目": "委託.通勤日額", "日": "2099-01", "理由": "前2"}]
