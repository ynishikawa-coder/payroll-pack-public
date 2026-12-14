"""前の答えを照らす口（qa-prior/1）の試験。表・原本URL・対象はすべて作り物。

防ぐ故障: 11_調べの記録 の答えの行で答え済みを組み、設問.まとめる が網の空で出し直した問いを赤にして窓を行き止まらせる
（答え済みかは網の空で決まる＝返すのは checked だけ）。取り下げた問い・範囲か会社の無い問いを黙って checked にせず、CLI の保護も保つ。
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
from 入口 import 調べの記録  # noqa: E402

会社 = "作り物の会社"
別会社 = "別の作り物の会社"


def 範囲(項目, 対象="会社", *, 単位="支給月", 開始="2099-01"):
    """種.範囲の字 の形の 1 欄（単位は作り物の記録に残すだけで、効く月は 開始 の月）。"""
    return [{"段": "会社" if 対象 == "会社" else "人", "対象": 対象, "項目": 項目, "始め": 開始[:7], "終わり": ""}]


休憩 = 範囲("時間.休憩の表")
通勤 = 範囲("委託.通勤日額", "1")
端数 = 範囲("端数.時間給の丸め")
支給日 = 範囲("支払.支給日")
退勤二郎 = 範囲("退勤の時刻", "2", 単位="日付", 開始="2099-01-05")


def 記録(鍵, 文, 確認範囲, 回答="", *, 値=None, 社=会社, 仕事="締め", 月="2099-01", 月ごと="毎月", 原本=None,
         番号=None, 移した=None):
    """原本と答えの行を別々に明示する。値か 移した がある時だけ 11_調べの記録 に答えの行を作る（原本だけの答えは行を作らない）。"""
    return {"鍵": 鍵, "社": 社, "文": 文, "範囲": 確認範囲, "回答": 回答, "値": 値, "仕事": 仕事,
            "月": 月, "月ごと": 月ごと, "原本": f"https://example.invalid/received/{鍵}" if 原本 is None else 原本,
            "番号": 番号 or f"R-{鍵}", "移した": 移した}


ROWS = [
    記録("Q1", "休憩は退勤の時刻の境で引きますか", 休憩, "はい 境で引く", 値="退勤12:45超45分（12:00〜）"),
    記録("Q2", "作り物 一郎さんの通勤手当はいくらですか", 通勤, "分からない", 仕事="計算"),
    記録("Q3", "端数は切り捨てますか", 端数, "別の問いで聞き直す", 仕事="計算", 移した="Q4"),
    記録("Q5", "賞与の支給日はいつですか", 支給日, "7 月 10 日", 値="10", 社=別会社, 仕事="計算"),
]


def 答えの行(r) -> dict:
    """記録 → 11_調べの記録 の答えの行（芯の行）。別の問いへ移した答えは 原文「出し直し→<新しい問いの鍵>」の印。"""
    s = r["範囲"][0]
    return {"会社": r["社"] or 会社, "項目": s["項目"], "段": s["段"], "対象": None if s["段"] == "会社" else s["対象"],
            "値": None if r["移した"] else r["値"], "方法": "答え",
            "出所": {"資料": r["原本"], "場所": r["鍵"], "原文": f"出し直し→{r['移した']}" if r["移した"] else r["回答"]},
            "効く月": r["月"], "日付": "2099-01-06", "資料の版": r["番号"]}


def 格子たち(行たち, 取り下げ=()):
    """作り物の明示した記録 → タブ 1_問い・11_調べの記録。原文から値や範囲を推測しない。"""
    問, 答 = [qa.見出し("問い")], []
    for r in 行たち:
        鍵 = r["鍵"]
        if not any(x[0] == 鍵 for x in 問[1:]):
            状態 = qa.取り下げ if 鍵 in 取り下げ else (qa.答えた if r["回答"] else qa.聞いている)
            q = qa.問い(鍵, r["社"], r["月"], "2099-01-05", r["文"], f"https://example.invalid/question/{鍵}", 状態,
                       仕事=r["仕事"], 月ごと=r["月ごと"], 範囲=qa.範囲の字(json.dumps(r["範囲"], ensure_ascii=False)),
                       取り下げ="2099-01-07 作り物の取り下げ" if 鍵 in 取り下げ else "")
            問.append(qa._行の値("問い", q))
        if r["値"] is not None or r["移した"]:
            答.append(答えの行(r))
    頭 = 調べの記録.見出し()
    return {qa.Driveのタブ("問い"): 問, "11_調べの記録": [頭, *[[調べの記録.タブへ(a)[k] for k in 頭] for a in 答]]}


def rows(extra=()):
    return P.表の行たち(格子たち([*ROWS, *extra]))


def 問う(鍵, 文, 確認範囲, *, 社=会社, 仕事="締め"):
    return {"key": 鍵, "question": 文, "範囲": 確認範囲, "顧客ID": 社, "仕事": 仕事}


def test_答えの行が在っても答え済みにしない_同じ鍵の出し直しを配れる():
    """答えたかは網の空で決まる（設問.まとめる が出し直しを組む）＝11_調べの記録 の答えの行で答え済みを組まない（返すのは checked だけ）。"""
    qs = [{"key": P.鍵("Q1"), "question": ROWS[0]["文"]}, {"key": P.鍵("Q3"), "question": ROWS[2]["文"]},
          問う("L1", "休憩は退勤の時刻の境で引きますか？", 休憩)]
    res = P.照らす(qs, rows())
    assert set(res) == {"checked"} and set(res["checked"]) == {"Q1", "Q3", "L1"}


def test_言い回しだけ変えた問いは照らしたことにせず内部へ差し戻す():
    with pytest.raises(ValueError, match="構造化記録がない"):
        P.照らす([{"key": "L1", "question": "休憩は退勤の時刻の境で引きますか？"}], rows())
    # 範囲と会社が明示されれば照らせる（答え済みかは網の空で決まり、ここでは止めない）。
    res = P.照らす([問う("L1", "休憩は退勤の時刻の境で引きますか？", 休憩)], rows())
    assert set(res) == {"checked"} and "L1" in res["checked"]


def test_取り下げた問いは根拠を残しても採用しない():
    行 = P.表の行たち(格子たち(ROWS, 取り下げ={"Q1"}))
    assert any(r["問いの番号"] == "Q1" and r["取り下げ"] for r in 行)
    assert set(P.照らす([問う("L1", ROWS[0]["文"], 休憩)], 行)) == {"checked"}
    with pytest.raises(ValueError, match="取り下げた問い"):
        P.照らす([{"key": "Q1", "question": ROWS[0]["文"]}], 行)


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
    t = _表(tmp_path, {"11_調べの記録": 格子たち(ROWS)["11_調べの記録"]})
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
    assert json.loads(capsys.readouterr().out)["checked"]
    assert P.main(["--rows", t], stdin=io.StringIO(入)) == 0
    capsys.readouterr()
    空 = _表(tmp_path, 格子たち([{**r, "社": ""} for r in ROWS]))
    assert P.main(["--rows", 空, "--company", "新しい会社"], stdin=io.StringIO(入)) == 0


def test_値の表の命令が_qa_prior_1_を受けて_checked_を返す(tmp_path):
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
    assert set(out) == {"checked"} and set(out["checked"]) == {"Q1", "Q2"}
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
    assert _走らせる(tmp_path, 格子たち(ROWS)) == 0
    assert _走らせる(tmp_path, {**格子たち(ROWS), "質問": []}) == 0


def test_決まらない答えの行が在っても答え済みにしない():
    s = 範囲("退勤の時刻", "3", 単位="日付", 開始="2099-01-06")
    r = 記録("Q10", "作り物 三郎さんの 1 月 6 日の退勤の時刻は何時ですか", s, "まだ分からない")
    res = P.照らす([問う("L1", r["文"], s)], rows([r]))
    assert set(res) == {"checked"} and "L1" in res["checked"]

