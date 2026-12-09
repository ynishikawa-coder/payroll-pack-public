"""受領原本と適用範囲の部品試験。小さい作り物だけで、給与計算・外部 I/O は行わない。"""
from copy import deepcopy
from dataclasses import replace
from pathlib import Path
from types import SimpleNamespace
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

import 月次
from 初期設定 import 質問と回答 as qa
from 初期設定 import 入口の文脈 as 入口
from 月次 import 答えの書き戻し as 書
from tests import 質問と回答の作り物 as 作り物

顧, 社, 月 = "C900", "作り物", "2099-02"
人 = "E90001"


def 範囲(item, target=人, unit="継続", start="", end="", scene=""):
    p = {"単位": unit, **({"開始": start} if start else {}), **({"終了": end} if end else {})}
    return {"段": "会社" if target == "会社" else "人", "対象": target, "項目": item,
            "適用": p, **({"場面": scene} if scene else {})}


def 問(key, scopes, job="計算", state="答えた"):
    return qa.問い(key, 顧, 月, "2099-02-01", "作り物の確認", "", state, 仕事=job,
                 確認範囲=qa.確認範囲の字(scopes))


def 振(key, scope, val, *, source="作り物原本", dest="計算のルール", done=False):
    return qa.振り分け(key, 顧, scope["対象"], dest, scope["項目"], val, 月, done,
                     原本リンク=source, 適用する確認範囲=qa.確認範囲の字([scope]))


def 答(key, text, day, source, scope=None):
    s = scope or {}
    return 作り物.答えの行(key, text, 顧客ID=顧, 項目=s.get("項目", "作り物.答え"), 段=s.get("段", "会社"),
                     対象=s.get("対象"), 効く月=day[:7], 回答日=day, 原本リンク=source)


def 表(qs, rows, fs):
    return qa.表(問いたち=qs, 振り分けたち=fs, 調べの記録=rows)


def test_発生した日の答えが正本まで届いたら方針の問いで止め続けない():
    scene, day = "土曜に6時間を超える日", "2099-01-03"
    policy = 範囲("時間.休憩の出し方", target="会社", scene=scene)
    ds = 範囲(policy["項目"], unit="日付", start=day, scene=scene)
    q, qd = 問("Q-作-方針", [policy], "締め"), 問("Q-作-発生日", [ds], "締め")
    f = replace(振(q.鍵, policy, qa.起きた時に確かめる, dest="反映しない", done=True), 効く月="")
    fd = 振(qd.鍵, ds, day, source="作り物日の答え", dest="確定した勤怠の日", done=True)
    t = 表([q, qd], [答(q.鍵, "起きた時に確かめる", "2099-01-01", f.原本リンク, policy),
                    答(qd.鍵, "休憩1時間", "2099-02-01", fd.原本リンク, ds)], [f, fd])
    A = [{"会社": 社, "NO": 人, "日付": day, "日の種類": "勤務", "読み取りの確かめ": "確認済", "時刻の無い休憩": "0"}]
    B = [{"会社": 社, "NO": 人, "日付": day, "区間の種別": k, "始め": a, "終わり": b}
         for k, a, b in [("労働", "9:00", "17:00"), ("休憩", "12:00", "13:00")]]
    assert not 月次.止まりを集める(t, 顧, 月, 人たち=[人], 会社名=社, 表A=A, 表B=B)["止まり"]
    assert 月次.止まりを集める(表([q], t.調べの記録[:1], [f]), 顧, 月, 人たち=[人], 会社名=社, 表A=[], 表B=[])["止まり"]


def test_判定できない発生時の場面は未発生にせず対象の人だけ止める():
    s = 範囲("時間.休憩の出し方", scene="作り物の未対応場面")
    q = 問("Q-作-未対応場面", [s], "締め")
    f = 振(q.鍵, s, qa.起きた時に確かめる, dest="反映しない", done=True)
    t = 表([q], [答(q.鍵, "起きた時に確かめる", "2099-02-01", f.原本リンク, s)], [f])
    out = 月次.止まりを集める(t, 顧, 月, 人たち=[人, "E90002"], 会社名=社)
    assert {x["対象"] for x in out["止まり"]} == {人}
    assert all("判定" in x["何が"] and x["原本リンク"] == f.原本リンク for x in out["止まり"])


def test_旧自由文の未反映は原本だけ接続しても同じ問いに別の採用行があっても止める():
    q = 問("Q-作-旧自由文", [], "締め")
    a = 答(q.鍵, "作り物の自由文で届いた勤怠", "2099-02-01", "作り物原本")
    f = qa.振り分け(q.鍵, 顧, 人, "台帳/確定した勤怠", "月合計勤怠", "作り物の自由文", 月)
    known = qa.振り分け(q.鍵, 顧, "E90002", "締めのルール", "時間.月の所定時間", "150", 月,
                        反映済み=True, 原本リンク=a["出所"]["資料"])
    for extra in ([], [known]):
        for source in ("", a["出所"]["資料"]):
            t = 表([q], [a], [replace(f, 原本リンク=source), *extra])
            out = 月次.止まりを集める(t, 顧, 月, 人たち=[人, "E90002"], 会社名=社)
            assert {x["対象"] for x in out["止まり"]} == {人}
            assert any("まだ反映されていない" in x["何が"] for x in out["止まり"])


def test_異なる問いでも同じ日の同じ時刻を異値で決めたら順序によらず保留する():
    day = "2099-02-01"
    def row(key, what, val):
        s = 範囲(what, unit="日付", start=day)
        return {"会社": 社, "支給月": 月, "問いの番号": key, "反映先": "台帳/確定した勤怠",
                "何が無いか": what, "答えで変わる項目と人": 人, "回答": val, "問いの日付": day,
                "原本リンク": "作り物" + key, "確認範囲": [s]}
    rows = [row("Q-作-出1", "出の時刻が読めない", "9:00"), row("Q-作-出2", "出の時刻が読めない", "10:00")]
    for xs in (rows, list(reversed(rows))):
        out, _, stopped = 入口.日の答えと止まった答え(社, 月, xs, day, "2099-02-28", [人])
        assert not out and len(stopped) == 2
        assert all("食い違う" in x["訳"] for x in stopped)


def test_期待勤怠は問い印だけで作らず採用した原本の型付き値と全区間を照らす():
    day = "2099-02-01"
    s = 範囲("出の時刻が読めない", unit="日付", start=day)
    q = 問("Q-作-日", [s], "締め")
    f = 振(q.鍵, s, day, dest="確定した勤怠の日")
    d = {"会社": 社, "支給月": 月, "NO": 人, "日付": day, "日の種類": "勤務", "読み取りの確かめ": "確認済",
         "直した訳": "問い:" + q.鍵, "時刻の無い休憩": "0"}
    b = {"会社": 社, "支給月": 月, "NO": 人, "日付": day, "区間の番号": "1", "区間の種別": "労働",
         "始め": "09:00", "終わり": "17:00"}
    result = {"確定した勤怠": [d], "確定した勤怠の区間": [b]}
    assert not 書.期待する勤怠を作る([f], [q], result, 月)
    result["採用した日の答え"] = [{"問いの鍵": q.鍵, "原本リンク": f.原本リンク, "対象": 人,
                                  "確認範囲": [s], "日付": [day], "型付きの答え": {"時刻": {"出": "09:00"}}}]
    expected = 書.期待する勤怠を作る([f], [q], result, 月)
    actual = {"会社": {顧: {"台帳": {"確定した勤怠": [d], "確定した勤怠の区間": [b]}}}, "期待する勤怠": expected}
    assert 書.期待した勤怠と合う(f, actual, 月)
    wrong = deepcopy(actual)
    wrong["会社"][顧]["台帳"]["確定した勤怠の区間"][0]["終わり"] = "18:00"
    assert not 書.期待した勤怠と合う(f, wrong, 月)
    extra = deepcopy(actual)
    extra["会社"][顧]["台帳"]["確定した勤怠の区間"].append({**b, "区間の番号": "2"})
    assert not 書.期待した勤怠と合う(f, extra, 月)
    assert not 書.期待した勤怠と合う(replace(f, 原本リンク="作り物の新しい受領"), actual, 月)


def test_部分回答の問い印は適用した人と日だけ許す():
    day = "2099-02-01"
    s = 範囲("出の時刻が読めない", unit="日付", start=day)
    q = 問("Q-作-部分日", [s], "締め", "聞いている")
    f = 振(q.鍵, s, day, dest="確定した勤怠の日", done=True)
    t = 表([q], [答(q.鍵, "9:00", day, f.原本リンク, s)], [f])
    proof = 月次._直した訳の照らしの元(t, 顧, 支給月=月)
    assert proof["問いの番号たち"] == [] and proof["問いの確認範囲"]
    base = {"会社": 社, "支給月": 月, "NO": 人, "日付": day, "日の種類": "欠勤", "読み取りの確かめ": "確認済"}
    fixed = {**base, "日の種類": "休日", "直した訳": "問い:" + q.鍵}
    good = 月次.勤怠の照らし.照らす([base], [], [fixed], [], **proof)
    assert not any(x["種類"] == "直した訳の形" for x in good.挙がり)
    other = 月次.勤怠の照らし.照らす([{**base, "日付": "2099-02-02"}], [], [{**fixed, "日付": "2099-02-02"}], [], **proof)
    assert any(x["種類"] == "直した訳の形" for x in other.挙がり)
