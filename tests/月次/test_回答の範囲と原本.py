"""受領原本と適用範囲の部品試験。小さい作り物だけで、給与計算・外部 I/O は行わない。"""
from copy import deepcopy
from dataclasses import replace
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

import 月次
from 初期設定 import 質問と回答 as qa
from 初期設定 import 入口の文脈 as 入口
from 月次 import 答えの書き戻し as 書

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


def マスタ():
    return {"社員": [["顧客ID", "社員ID", "氏名"], [顧, 人, "作り物 一"]],
            "計算のルール": [["顧客ID", "段", "対象", "項目", "値", "適用開始", "出所"]],
            "人ごとの支給控除": [["顧客ID", "社員ID", "氏名", "項目", "額", "適用開始", "年度"]],
            "住民税と委託": [["顧客ID", "社員ID", "種", "額", "年度", "適用開始"]],
            "変更の記録": [["顧客ID", "記録日", "適用支給月", "社員ID", "氏名", "項目", "前の値", "新しい値",
                          "書類の名", "問いの番号", "確かめ", "型の名", "仕事"]]}


def test_同じ問いの独立した項目は確定した方だけ書き残差を原本と範囲で残す():
    good = 範囲("割増.法定内残業の率", start=月)
    bad = 範囲("割増.法定休日の率", start=月)
    q = 問("Q-作-部分", [good, bad])
    t = qa.表([q], [qa.答え(q.鍵, "一つは確定、もう一つは不明", "2099-02-01", "作り物原本")],
              [振(q.鍵, good, "1.25"), 振(q.鍵, bad, "分からない")])
    r = 書.範囲ごとの書き戻し(t, 顧, 月, 今日="2099-02-01", マスタ=マスタ())
    assert not r["赤"] and len(r["反映する範囲"]) == 1
    assert r["反映する範囲"][0]["何を"] == good["項目"]
    assert r["未解決"] and all(x["原本リンク"] == "作り物原本" for x in r["未解決"])
    written = 書.手順を当てる({(書._マスタ, k): v for k, v in マスタ().items()}, r["手順"])
    assert written[(書._マスタ, "計算のルール")][1][3:5] == [good["項目"], "1.25"]


def test_一月だけの人ごとの額を翌月以後にも効く行へ広げない():
    s = 範囲("委託.月給", unit="支給月", start=月)
    q = 問("Q-作-有限", [s])
    f = 振(q.鍵, s, "15500", dest="マスタ/人ごとの支給控除")
    t = qa.表([q], [qa.答え(q.鍵, "この月だけ15500", "2099-02-01", f.原本リンク)], [f])
    r = 書.範囲ごとの書き戻し(t, 顧, 月, 今日="2099-02-01", マスタ=マスタ())
    assert not r["手順"] and not r["反映する範囲"] and r["未解決"]
    assert "終了後" in r["未解決"][0]["訳"]


def test_JSONの公開口も有限の額を継続マスタへ書かず未解決で返す():
    from dataclasses import asdict
    import json
    import subprocess
    s = 範囲("委託.月給", unit="支給月", start=月)
    q = 問("Q-作-有限CLI", [s])
    f = 振(q.鍵, s, "15500", dest="マスタ/人ごとの支給控除")
    a = qa.答え(q.鍵, "この月だけ15500", "2099-02-01", f.原本リンク)
    inp = {"問いたち": [asdict(q)], "答えたち": [asdict(a)], "振り分けたち": [asdict(f)],
           "顧客ID": 顧, "支給月": 月, "今日": "2099-02-01", "マスタ": マスタ()}
    r = subprocess.run([sys.executable, str(Path(書.__file__))], input=json.dumps(inp, ensure_ascii=False),
                       text=True, capture_output=True, check=False)
    out = json.loads(r.stdout)
    assert r.returncode == 2 and not out["手順"] and not out["赤"]
    assert len(out["未解決"]) == 1 and "終了後" in out["未解決"][0]["訳"]


def test_何をが空でも埋込反映先と違う項目の回答で別の値を書かない():
    s = 範囲("支払.支給日", target="会社", start=月)
    q = 問("Q-作-反映先違い", [s])
    f = replace(振(q.鍵, s, "末", dest="マスタ/会社/支払.締め日"), 何を="")
    t = qa.表([q], [qa.答え(q.鍵, "月末", "2099-02-01", f.原本リンク)], [f])
    master = {**マスタ(), "会社": [["顧客ID", "項目", "今の値", "適用開始"], [顧, "支払.締め日", "20", 月]]}
    r = 書.範囲ごとの書き戻し(t, 顧, 月, 今日="2099-02-01", マスタ=master)
    assert not r["手順"] and not r["反映する範囲"] and r["未解決"]
    matching = replace(q, 確認範囲=qa.確認範囲の字([範囲("支払.締め日", target="会社", start=月)]))
    matching_f = replace(f, 適用する確認範囲=matching.確認範囲)
    assert qa.振り分けの確認範囲(matching_f, matching)[0]["項目"] == "支払.締め日"


def test_同じ問いの別年度の受領を混ぜず採用した原本の年度だけを書く():
    s = 範囲("住民税.7月以降", unit="年度", start="2100")
    q = 問("Q-作-年度", [s])
    f = replace(振(q.鍵, s, "10000", source="作り物2100", dest="マスタ/人ごとの支給控除"), 効く月="2100-07")
    a = [qa.答え(q.鍵, "前の年", "2099-06-01", "作り物2099", "2099"),
         qa.答え(q.鍵, "今年", "2100-06-01", "作り物2100", "2100")]
    r = 書.振り分けの書き戻し([f], 顧, "2100-07", 今日="2100-06-01", マスタ=マスタ(), 答えたち=a, 問いたち=[q])
    assert not r["赤"], r
    rows = [x for x in r["手順"] if x["タブ"] == "住民税と委託"]
    assert rows[0]["値"][0]["年度"] == "2100"


def test_マスタに値があっても未確定訂正は実際に広い段を使う人だけ止める():
    item = "割増.法定内残業の率"
    s = 範囲(item, target="会社", start=月)
    q1, q2 = 問("Q-作-前", [s]), 問("Q-作-訂正", [s])
    a1 = qa.答え(q1.鍵, "1.0", "2099-02-01", "作り物旧")
    a2 = qa.答え(q2.鍵, "訂正値は確認中", "2099-02-02", "作り物新", 訂正元=qa.訂正元の字([
        {"問いの鍵": q1.鍵, "原本リンク": a1.原本リンク, "範囲": [s]}]))
    t = qa.表([q1, q2], [a1, a2], [振(q1.鍵, s, "1.0", source=a1.原本リンク, done=True)])
    people = [人, "E90002", "E90003"]
    r = {"決まり": {(社, n): {item: 1.0, "勤務の型": {"通常": {}, "個別": {item: 1.4}}} for n in people},
         "人": {(社, 人): {}, (社, "E90002"): {item: 1.2}, (社, "E90003"): {}}}
    out = 月次.止まりを集める(t, 顧, 月, 人たち=people, 解いた=r, 会社名=社,
                        文脈={"人の型": {人: "通常", "E90002": "通常", "E90003": "個別"}})
    assert {x["対象"] for x in out["止まり"]} == {人}
    assert all(x["問いの鍵"] == q2.鍵 for x in out["止まり"])


def test_発生した日の答えが正本まで届いたら方針の問いで止め続けない():
    scene, day = "土曜に6時間を超える日", "2099-01-03"
    policy = 範囲("時間.休憩の出し方", target="会社", scene=scene)
    ds = 範囲(policy["項目"], unit="日付", start=day, scene=scene)
    q, qd = 問("Q-作-方針", [policy], "締め"), 問("Q-作-発生日", [ds], "締め")
    f = replace(振(q.鍵, policy, qa.起きた時に確かめる, dest="反映しない", done=True), 効く月="")
    fd = 振(qd.鍵, ds, day, source="作り物日の答え", dest="確定した勤怠の日", done=True)
    t = qa.表([q, qd], [qa.答え(q.鍵, "起きた時に確かめる", "2099-01-01", f.原本リンク),
                       qa.答え(qd.鍵, "休憩1時間", "2099-02-01", fd.原本リンク)], [f, fd])
    A = [{"会社": 社, "NO": 人, "日付": day, "日の種類": "勤務", "読み取りの確かめ": "確認済", "時刻の無い休憩": "0"}]
    B = [{"会社": 社, "NO": 人, "日付": day, "区間の種別": k, "始め": a, "終わり": b}
         for k, a, b in [("労働", "9:00", "17:00"), ("休憩", "12:00", "13:00")]]
    assert not 月次.止まりを集める(t, 顧, 月, 人たち=[人], 会社名=社, 表A=A, 表B=B)["止まり"]
    assert 月次.止まりを集める(qa.表([q], [t.答えたち[0]], [f]), 顧, 月, 人たち=[人], 会社名=社, 表A=[], 表B=[])["止まり"]


def test_判定できない発生時の場面は未発生にせず対象の人だけ止める():
    s = 範囲("時間.休憩の出し方", scene="作り物の未対応場面")
    q = 問("Q-作-未対応場面", [s], "締め")
    f = 振(q.鍵, s, qa.起きた時に確かめる, dest="反映しない", done=True)
    t = qa.表([q], [qa.答え(q.鍵, "起きた時に確かめる", "2099-02-01", f.原本リンク)], [f])
    out = 月次.止まりを集める(t, 顧, 月, 人たち=[人, "E90002"], 会社名=社)
    assert {x["対象"] for x in out["止まり"]} == {人}
    assert all("判定" in x["何が"] and x["原本リンク"] == f.原本リンク for x in out["止まり"])


def test_旧自由文の未反映は原本だけ接続しても同じ問いに別の採用行があっても止める():
    q = 問("Q-作-旧自由文", [], "締め")
    a = qa.答え(q.鍵, "作り物の自由文で届いた勤怠", "2099-02-01", "作り物原本")
    f = qa.振り分け(q.鍵, 顧, 人, "台帳/確定した勤怠", "月合計勤怠", "作り物の自由文", 月)
    known = qa.振り分け(q.鍵, 顧, "E90002", "締めのルール", "時間.月の所定時間", "150", 月,
                        反映済み=True, 原本リンク=a.原本リンク)
    for extra in ([], [known]):
        for source in ("", a.原本リンク):
            t = qa.表([q], [a], [replace(f, 原本リンク=source), *extra])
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
    t = qa.表([q], [qa.答え(q.鍵, "9:00", day, f.原本リンク)], [f])
    proof = 月次._直した訳の照らしの元("# 作り物", None, t, 顧, 支給月=月)
    assert proof["問いの番号たち"] == [] and proof["問いの確認範囲"]
    base = {"会社": 社, "支給月": 月, "NO": 人, "日付": day, "日の種類": "欠勤", "読み取りの確かめ": "確認済"}
    fixed = {**base, "日の種類": "休日", "直した訳": "問い:" + q.鍵}
    good = 月次.勤怠の照らし.照らす([base], [], [fixed], [], **proof)
    assert not any(x["種類"] == "直した訳の形" for x in good.挙がり)
    other = 月次.勤怠の照らし.照らす([{**base, "日付": "2099-02-02"}], [], [{**fixed, "日付": "2099-02-02"}], [], **proof)
    assert any(x["種類"] == "直した訳の形" for x in other.挙がり)
