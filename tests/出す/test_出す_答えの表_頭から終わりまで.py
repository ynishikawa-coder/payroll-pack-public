"""質問と回答が 2 タブ（1_問い・2_答え＝答えの表）の会社で、出口/出す.py の頭（締め）から終わり（計算・出す物）まで通す試験。値は全部作り物。

防ぐ故障: 2 タブの本を渡すと、古い 3 タブの口（質問と回答.採用を解く・表で受ける・振り分けたち）を呼ぶ所で落ちる＝
  答えの表へ移した会社は月が回らない。開いた問いがある人だけを止め、ほかの人は通す（足りない人は計算せず止める）。
作り方は test_出す_頭から終わりまで.py に乗せる（替えるのは drive口.開く だけ・月次の奥は本物）。
"""
import json
import sys
from pathlib import Path

ここ = Path(__file__).resolve().parent
sys.path.insert(0, str(ここ))
import test_出す_頭から終わりまで as 頭  # noqa: E402

置, 作, 手, 出す, 顧 = 頭.置, 頭.作, 頭.手, 頭.出す, 頭.顧


def _答えの表の本(問いたち=()):
    from 初期設定 import 答えの表 as t
    return {"1_問い": [list(t.問いの列), *[[q.get(c, "") for c in t.問いの列] for q in 問いたち]],
            "2_答え": [list(t.答えの列)]}


def _会社の値(問いたち=(), 締めで問いを見る=False):
    """作り物の会社 1 社分。質問と回答 は 2 タブの本（締める前に Drive の本を置き替える＝締めも 2 タブを読む）。"""
    値 = 頭._会社の値()
    元の締める = 値["台帳"]["締まった勤怠"]
    本 = _答えの表の本(問いたち)

    def 置き替えて締める(d, 根id, ids):
        d.物[ids["質問と回答"]]["タブ"] = {k: [list(r) for r in g] for k, g in 本.items()}
        元の締める(d, 根id, ids)
    値["台帳"]["締まった勤怠"] = 置き替えて締める
    return 値


def _締めも問いを見る会社の値(問いたち):
    """締める時にも 2 タブの本の問いを残す（頭._締まった勤怠 は締める間だけ問いを消す＝ここでは消さずに締めの口を回す）。"""
    値 = 頭._会社の値()
    本 = _答えの表の本(問いたち)

    def 締める(d, 根id, ids):
        import contextlib
        import io
        import drive口
        d.物[ids["質問と回答"]]["タブ"] = {k: [list(r) for r in g] for k, g in 本.items()}
        元の開く, buf = drive口.開く, io.StringIO()
        drive口.開く = lambda **_: d
        try:
            with contextlib.redirect_stdout(buf):
                code = 出す.main(["--会社", 手.会社, "--支給年月", "202702", "--回", "給与", "--根", 根id, "--締める", "2027-02-20"])
        finally:
            drive口.開く = 元の開く
        out = json.loads(buf.getvalue())
        assert code == 0, out
        頭._締めの返り.append(out)
    値["台帳"]["締まった勤怠"] = 締める
    return 値


def _問い(鍵, 対象):
    from 初期設定 import 質問と回答 as qa
    return {"問いの鍵": 鍵, "顧客ID": 顧, "聞いた支給月": "2027-02", "聞いた日": "2027-02-01", "問いの文": "作り物の問い",
            "確認範囲": qa.確認範囲の字([{"段": "人", "対象": 対象, "項目": "基本給", "適用": {"単位": "支給月", "開始": "2027-02"}}])}


def _回す(monkeypatch, capsys, 値):
    import drive口
    d, 根id, ids = 置._事務所(("2027.02支給（1月分）",), 年=2027, 会社の値=値)
    assert set(d.物[ids["質問と回答"]]["タブ"]) == {"1_問い", "2_答え"}
    monkeypatch.setattr(drive口, "開く", lambda **_: d)
    capsys.readouterr()
    code = 出す.main(["--会社", 手.会社, "--支給年月", "202702", "--回", "給与", "--根", 根id])
    return code, json.loads(capsys.readouterr().out)


def test_答えの無い人がいなければ全員が締まって計算まで通る(monkeypatch, capsys):
    頭._締めの返り.clear()
    code, out = _回す(monkeypatch, capsys, _会社の値())
    [締] = 頭._締めの返り
    assert sorted(str(x) for x in 締["締めた"]) == sorted(作.人たち) and not 締["止めた人"], 締
    assert code == 0 and out["出した"] is True and out["除いた人"] == [] and not out.get("止まり"), out
    人 = {x.物: set(x.人) for x in 出す.出す物たち(_取る(monkeypatch, capsys))}
    assert 人["取り込み"] == set(作.人たち)


def _取る(monkeypatch, capsys):
    """もう一度回して 月次が組んだ出す物を取る（出す物の人の照らし用）。"""
    取った = {}
    元の = 出す.読んで回す

    def 写す(*a, **k):
        o, 赤 = 元の(*a, **k)
        取った["o"] = o
        return o, 赤
    monkeypatch.setattr(出す, "読んで回す", 写す)
    code, out = _回す(monkeypatch, capsys, _会社の値())
    assert code == 0, out
    return 取った["o"]


def test_開いた問いがある人だけが止まり_ほかの人は計算まで通る(monkeypatch, capsys):
    code, out = _回す(monkeypatch, capsys, _会社の値([_問い("Q-作り物-F01", "0002")]))
    assert code == 0 and out["出した"] is True and out["全体完了"] is False, out
    除 = 頭._除いた(out)
    assert set(除) == {"0002"} and "Q-作り物-F01" in 除["0002"], out
    assert {(s["対象"], s["問いの鍵"]) for s in out["止まり"]} == {("0002", "Q-作り物-F01")}, out


def test_締めも2タブの本を読み_開いた問いの人だけ締めず_ほかの人は締まって計算まで通る(monkeypatch, capsys):
    頭._締めの返り.clear()
    code, out = _回す(monkeypatch, capsys, _締めも問いを見る会社の値([_問い("Q-作り物-F02", "0002")]))
    [締] = 頭._締めの返り
    assert sorted(str(x) for x in 締["締めた"]) == sorted(set(作.人たち) - {"0002"}), 締
    assert "0002" in json.dumps(締["止めた人"], ensure_ascii=False) and "Q-作り物-F02" in json.dumps(締, ensure_ascii=False), 締
    assert code == 0 and out["出した"] is True and out["全体完了"] is False, out
    assert set(頭._除いた(out)) == {"0002"}, out
