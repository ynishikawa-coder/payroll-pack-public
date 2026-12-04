"""現物の読取りだけで進捗を確かめ、将来の問い・他人の変更を今月へ混ぜない。"""
from dataclasses import replace
from copy import deepcopy
from datetime import date, timedelta

import pytest

from 初期設定 import 質問と回答 as qa
from 管理表 import 月の状態 as 状態
from 月次 import 月の根拠 as 根拠


@pytest.fixture
def 質問の口(monkeypatch):
    from 出口 import 出す
    from 月次 import 反映済みを照らす as 反映
    t = qa.表()
    頁 = []
    monkeypatch.setattr(出す, "_質問と回答を読む", lambda *args: t)
    monkeypatch.setattr(根拠, "_問いの送付記録", lambda *args: 頁)
    monkeypatch.setattr(反映, "実物を読む", lambda 口, p, fs, qs: {"": (fs, {"作り物の反映先": True})})
    monkeypatch.setattr(qa, "照らす", lambda f, 実物, **kw: f.値 == "一致")
    return t, 頁


def 問い(月="2099-01", **kw):
    return qa.問い("Q-作り物", "901", 月, "2099-01-01", "作り物の問い", "作り物のページ",
                    状態=kw.pop("状態", qa.答えた), 月ごと=kw.pop("月ごと", "一度"), **kw)


def 振り分け(月="2099-01", **kw):
    return qa.振り分け("Q-作り物", "901", "会社", "マスタ/計算のルール", "時間.制度",
                         kw.pop("値", "一致"), 効く月=月, 反映済み=kw.pop("反映済み", True), **kw)


def 読む(e=None):
    return 根拠.問いを読む(object(), {"顧客ID": "901"}, "209902", e or {})


def test_過去の一度の回答が実反映済みなら当月の再送を要求しない(質問の口):
    t, _ = 質問の口
    t.問いたち.append(問い())
    t.答えたち.append(qa.答え("Q-作り物", "作り物の確定した回答", "2099-01-01", "答えの原本/作り物.txt"))
    t.振り分けたち.append(振り分け())
    結果 = 状態.評価する(読む())
    assert 結果["確認事項の送付"] == "不要"
    assert 結果["回答・設定反映"] == "完了"


def test_全角と余白つきの会社IDも問いと旧形式の振分けを同じ会社として読む(質問の口, monkeypatch):
    t, _ = 質問の口
    # 旧版の振り分け読込も、既存の採用の正本と同じ会社の照合を使う。
    monkeypatch.delattr(qa, "採用を解く", raising=False)
    t.問いたち.append(replace(問い(), 顧客ID="　９０１ \t"))
    t.振り分けたち.append(replace(振り分け(), 顧客ID=" ９０１　"))
    t.問いたち.append(replace(問い(), 鍵="Q-作り物の別会社", 顧客ID="902", 状態=qa.聞いている))
    e = 読む()
    assert e["工程"]["回答・設定反映"]["対象"] == 1
    assert e["工程"]["回答・設定反映"]["完了"] == 1
    assert 状態.評価する(e)["回答・設定反映"] == "完了"


def test_同じ過去回答でも反映先が一致しなければ回答反映は完了でない(質問の口):
    t, _ = 質問の口
    t.問いたち.append(問い())
    t.答えたち.append(qa.答え("Q-作り物", "作り物の確定した回答", "2099-01-01", "答えの原本/作り物.txt"))
    t.振り分けたち.append(振り分け(値="現物と違う"))
    結果 = 状態.評価する(読む())
    assert 結果["回答・設定反映"] == "未着手"
    assert 結果["確認事項の送付"] != "不要"


def test_当月に聞いた質問でも将来月だけの回答を今月の残件にしない(質問の口):
    t, _ = 質問の口
    t.問いたち.append(問い("2099-02"))
    t.振り分けたち.append(振り分け("2099-03", 反映済み=False))
    e = 読む({"質問の評価済み": ["作り物の当月原本評価"], "質問評価が現在": True})
    結果 = 状態.評価する(e)
    assert 結果["回答・設定反映"] == "不要"
    assert 結果["確認事項の送付"] == "不要"


def test_過去の実送付記録は現在も適用する未回答の同じ問いに使える(質問の口):
    t, 頁 = 質問の口
    候補 = 振り分け("2099-02", 反映済み=False, 選択肢="候補")
    t.問いたち.append(問い(状態=qa.聞いている, 選択肢の振り分け={"候補": [候補]}))
    t.振り分けたち.append(候補)
    頁.append({"支給年月": "209901", "確認ページ": "作り物のページ", "問いの鍵": '["Q-作り物"]',
              "実送付日時": "2099-01-20T10:00:00+09:00", "実送付根拠": "作り物の送付記録", "ページ版": "版1",
              "実送付版": "版1", "実送付問いの鍵": '["Q-作り物"]'})
    結果 = 状態.評価する(読む())
    assert 結果["確認事項の送付"] == "完了"
    assert 結果["回答・設定反映"] == "未着手"
    頁[0]["確認ページ"] = "前の差し替えられたページ"
    assert 状態.評価する(読む())["確認事項の送付"] == "未着手"


def test_同じURLの新しい版は前の版の送付で完了にしない(質問の口):
    t, 頁 = 質問の口
    候補 = 振り分け("2099-02", 反映済み=False, 選択肢="候補")
    t.問いたち.append(問い(状態=qa.聞いている, 選択肢の振り分け={"候補": [候補]}))
    t.振り分けたち.append(候補)
    頁.extend([
        {"支給年月": "209901", "載せた日": "20990119", "確認ページ": "作り物のページ",
         "ページ版": "版1", "問いの鍵": '["Q-作り物"]', "実送付版": "版1", "実送付問いの鍵": '["Q-作り物"]',
         "実送付日時": "2099-01-20T10:00:00+09:00", "実送付根拠": "作り物の送付記録"},
        {"支給年月": "209902", "載せた日": "20990201", "確認ページ": "作り物のページ",
         "ページ版": "版2", "問いの鍵": '["Q-作り物"]'},
    ])
    assert 状態.評価する(読む())["確認事項の送付"] == "要再処理"
    頁[1].update({"実送付版": "版2", "実送付問いの鍵": '["Q-作り物"]',
                 "実送付日時": "2099-02-02T10:00:00+09:00", "実送付根拠": "作り物の新しい送付記録"})
    assert 状態.評価する(読む())["確認事項の送付"] == "完了"


def test_空の質問表だけで不要にはしない(質問の口):
    結果 = 状態.評価する(読む())
    assert 結果["確認事項の送付"] == 結果["回答・設定反映"] == "記録未確認"


def test_古い未分類の問いを不要で隠さず記録未確認に残す(質問の口):
    t, _ = 質問の口
    t.問いたち.append(問い(状態=qa.聞いている, 月ごと=""))
    e = 読む({"質問の評価済み": ["作り物の当月原本評価"]})
    結果 = 状態.評価する(e)
    assert 結果["確認事項の送付"] == 結果["回答・設定反映"] == "記録未確認"
    assert "適用先未確認" in 結果["残件"]


def test_毎月の問いは前月の答えを当月に再利用しない(質問の口):
    t, _ = 質問の口
    t.問いたち.append(問い(月ごと="毎月"))
    t.振り分けたち.append(振り分け())
    assert 状態.評価する(読む())["回答・設定反映"] == "記録未確認"


def test_採用の正本が在れば起きた時だけの条件を現在の未反映にしない(質問の口, monkeypatch):
    t, _ = 質問の口
    t.問いたち.append(問い("2099-02"))
    t.振り分けたち.append(振り分け("2099-02", 反映済み=False))
    seen = []
    def 採用を解く(*args, **kw):
        seen.append(kw)
        return {"採用": [], "確認済み": [], "未解決": [], "起きた時": [{"問いの鍵": "Q-作り物"}], "使わない": []}
    monkeypatch.setattr(qa, "採用を解く", 採用を解く, raising=False)
    # 正本の止まりはこの条件を当月の対象へ入れない。
    import 月次
    monkeypatch.setattr(月次, "止まりを集める", lambda *args: {})
    e = 読む({"質問の評価済み": ["作り物の原本評価"], "質問評価が現在": True})
    assert seen == [{"支給月": "2099-02"}]
    assert 状態.評価する(e)["回答・設定反映"] == "不要"


def test_採用済みの一部と未解決の残りを同じ問いでも分ける(質問の口, monkeypatch):
    t, _ = 質問の口
    q = 問い("2099-02")
    f = 振り分け("2099-02")
    t.問いたち.append(q)
    t.振り分けたち.append(f)
    範囲 = {"段": "人", "対象": "人甲", "項目": "作り物の項目", "適用": {"単位": "支給月", "開始": "2099-02", "終了": "2099-02"}}
    monkeypatch.setattr(qa, "採用を解く", lambda *args, **kw: {
        "採用": [{"問いの鍵": q.鍵, "振り分け": f, "範囲": 範囲}], "確認済み": [], "起きた時": [], "使わない": [],
        "未解決": [{"問いの鍵": q.鍵, "範囲": {**範囲, "対象": "人乙"}, "適用待ち": False, "訳": "残る人の回答が未確定"}]}, raising=False)
    e = 読む()
    assert e["工程"]["回答・設定反映"]["対象"] == 2
    assert e["工程"]["回答・設定反映"]["完了"] == 1
    assert 状態.評価する(e)["回答・設定反映"] == "一部完了"


def test_受領原本の無い旧済印は現在の完了にしない(質問の口):
    t, _ = 質問の口
    t.問いたち.append(問い())
    t.振り分けたち.append(振り分け())
    assert 状態.評価する(読む())["回答・設定反映"] == "記録未確認"


def test_反映不要の確認は正本の受領範囲で完了し済印を要求しない(質問の口):
    t, _ = 質問の口
    s = {"段": "会社", "対象": "会社", "項目": "その月だけの物",
         "適用": {"単位": "支給月", "開始": "2099-02", "終了": "2099-02"}}
    q = replace(問い("2099-02"), 確認範囲=qa.確認範囲の字([s]))
    a = qa.答え(q.鍵, "読んだとおり", "2099-02-01", "答えの原本/作り物の確認.txt")
    f = qa.振り分け(q.鍵, "901", "会社", qa.反映しない, s["項目"], "読んだとおり", "2099-02",
                   原本リンク=a.原本リンク, 適用する確認範囲=q.確認範囲)
    t.問いたち.append(q)
    t.答えたち.append(a)
    t.振り分けたち.append(f)
    assert 状態.評価する(読む())["回答・設定反映"] == "完了"


@pytest.mark.parametrize("月", ["2099-02", "2099-03"])
@pytest.mark.parametrize("文脈あり", [True, False])
@pytest.mark.parametrize("値", ["打刻どおり", "たぶん打刻どおり", "分からない"])
def test_日別出勤の回答は勤怠期に同じ日があっても別支給月の分母にしない(質問の口, 月, 文脈あり, 値):
    import 月次
    t, _ = 質問の口
    s = {"段": "人", "対象": "人甲", "項目": "時間.時給者の遅れた出勤", "場面": "遅れた出勤の日",
         "適用": {"単位": "日付", "開始": "2099-02-03", "終了": "2099-02-03"}, "効く月": "2099-02"}
    q = replace(問い("2099-02"), 仕事="締め", 確認範囲=qa.確認範囲の字([s]))
    a = qa.答え(q.鍵, "作り物の日の出勤についての回答", "2099-02-25", "答えの原本/作り物の出勤.txt")
    f = qa.振り分け(q.鍵, "901", "人甲", "確定した勤怠の日", s["項目"], 値, "2099-02", True,
                   原本リンク=a.原本リンク, 適用する確認範囲=q.確認範囲)
    t.問いたち.append(q)
    t.答えたち.append(a)
    t.振り分けたち.append(f)
    p = {"顧客ID": "901", "会社": "作り物"}
    i = {"対象の鍵": ["人甲"], "置き場": p, "この月の台帳": {"確定した勤怠": []},
         "文脈": {"期間の始め": "2099-02-01", "期間の終わり": "2099-02-28"}} if 文脈あり else None
    stop = 月次.止まりを集める(t, "901", 月, 人たち=["人甲"], 文脈=i["文脈"] if i else None, 会社名="作り物")
    rows, pending, opened, unknown = 根拠._現在の確認範囲(t, qa, "901", 月, [q], stop, i)
    e = 根拠.問いを読む(object(), p, 月.replace("-", ""),
                    {"質問の評価済み": ["作り物の当月原本評価"], "質問評価が現在": True}, i)
    stage = e["工程"]["回答・設定反映"]
    if 月 == "2099-02":
        assert rows or pending or opened or unknown
        assert stage["対象"] >= 1
        assert 状態.評価する(e)["回答・設定反映"] not in ("完了", "不要")
        if 値 == "打刻どおり":
            assert len(rows) == 1 and not stop["止まり"]
        else:
            assert stop["止まり"]
    else:
        assert not stop["止まり"]
        assert not rows and not pending and not opened and not unknown
        assert stage["対象"] == 0 and not stage.get("再処理")
        assert 状態.評価する(e)["回答・設定反映"] == "不要"


@pytest.mark.parametrize("月,対象数", [("2099-01", 0), ("2099-02", 1), ("2099-03", 1)])
def test_同じ項目でも継続する設定の回答は適用開始以後の分母に残す(質問の口, 月, 対象数):
    import 月次
    t, _ = 質問の口
    s = {"段": "人", "対象": "人甲", "項目": "時間.時給者の遅れた出勤",
         "適用": {"単位": "継続", "開始": "2099-02"}, "効く月": "2099-02"}
    q = replace(問い("2099-02"), 仕事="締め", 確認範囲=qa.確認範囲の字([s]))
    a = qa.答え(q.鍵, "以後は始業から", "2099-02-01", "答えの原本/作り物の継続設定.txt")
    f = qa.振り分け(q.鍵, "901", "人甲", "マスタ/計算のルール", s["項目"], "始業から", "2099-02", True,
                   原本リンク=a.原本リンク, 適用する確認範囲=q.確認範囲)
    t.問いたち.append(q)
    t.答えたち.append(a)
    t.振り分けたち.append(f)
    stop = 月次.止まりを集める(t, "901", 月, 人たち=["人甲"])
    rows, pending, opened, unknown = 根拠._現在の確認範囲(t, qa, "901", 月, [q], stop)
    assert len(rows) == 対象数
    assert not pending and not opened and not unknown


@pytest.mark.parametrize("出,残る", [("08:59", False), ("09:01", True), ("", True)])
def test_継続する発生時の出勤確認は翌支給月の発生と未観測を落とさない(質問の口, 出, 残る):
    t, _ = 質問の口
    s = {"段": "人", "対象": "人甲", "項目": "時間.時給者の遅れた出勤", "場面": "遅れた出勤の日",
         "適用": {"単位": "継続", "開始": "2099-02"}, "効く月": "2099-02"}
    q = replace(問い("2099-02"), 仕事="締め", 確認範囲=qa.確認範囲の字([s]))
    a = qa.答え(q.鍵, qa.起きた時に確かめる, "2099-02-01", "答えの原本/作り物の発生時確認.txt")
    f = qa.振り分け(q.鍵, "901", "人甲", qa.反映しない, s["項目"], qa.起きた時に確かめる, "2099-02", True,
                   原本リンク=a.原本リンク, 適用する確認範囲=q.確認範囲)
    t.問いたち.append(q)
    t.答えたち.append(a)
    t.振り分けたち.append(f)
    p = {"顧客ID": "901", "会社": "作り物"}
    day = {"会社": "作り物", "NO": "人甲", "支給月": "2099-03", "日付": "2099-02-03",
           "日の種類": "勤務", "読み取りの確かめ": "確認済"}
    segment = {**day, "区間の番号": "1", "区間の種別": "労働", "始め": 出, "終わり": "18:00", "時刻の出所": "打刻"}
    i = {"対象の鍵": ["人甲"], "置き場": p,
         "文脈": {"期間の始め": "2099-02-01", "期間の終わり": "2099-02-28"},
         "解いた": {"決まり": {("作り物", "人甲"): {"時間.所定の始業": "09:00", "支払.賃金の形": "時給"}}},
         "この月の台帳": {"確定した勤怠": [day], "確定した勤怠の区間": [segment]}}
    e = 根拠.問いを読む(object(), p, "209903",
                    {"質問の評価済み": ["作り物の当月原本評価"], "質問評価が現在": True}, i)
    assert bool(e["工程"]["回答・設定反映"]["対象"]) is 残る
    assert (状態.評価する(e)["回答・設定反映"] == "不要") is not 残る


@pytest.fixture
def 日の回答の場(monkeypatch):
    """実QA読戻しと月同期だけを通す小さい日・区間。給与マスタ一揃いは置かない。"""
    from types import SimpleNamespace
    import drive口
    import 月次
    from drive口.作り物 import 作り物のDrive
    from 初期設定 import 型の口, _書く口の証 as 証
    from 管理表 import 管理表 as 管
    from 月次 import 月の表 as 月, 答えの書き戻し as 書
    monkeypatch.setitem(証._鍵たち, str(証._鍵の場所()), b"fictional-proof-key-for-unit-test")
    d = 作り物のDrive()
    root = d.根を作る("作り物の根")
    sid = d.シートを作る(root, "管理表", [t["名"] for t in 管.型()["タブ"]])
    for t in 管.型()["タブ"]:
        h = 管.見出し(t["タブ"])
        d.格子を広げる(sid, t["名"], 100, len(h))
        d.表へ書く(sid, drive口.範囲(t["名"], "A1"), [h])
    company = {"顧客ID": "901", "会社": "作り物", "組": "作り物", "状態": "毎月", "本番開始支給月": "209901"}
    h = 管.見出し("会社")
    cg = [h, [company.get(k, "") for k in h]]
    d.表へ書く(sid, drive口.範囲(管.Driveのタブ("会社"), "A1"), cg)
    qid = d.シートを作る(root, qa.ファイル(), [qa.Driveのタブ(t) for t in qa.タブたち])
    tabs = ("確定した勤怠", "確定した勤怠の区間")
    names = {k: 型の口.タブの名(型の口.名("台帳"), k) for k in tabs}
    bid = d.シートを作る(root, "台帳_2099", list(names.values()))
    p = {**company, "管理表": sid, "事務所": sid, "会社の一覧の格子": cg, qa.ファイル(): qid,
         "台帳_2099": bid, "台帳": bid, 型の口.名("履歴"): d.フォルダを作る(root, 型の口.名("履歴"))}
    s = {"段": "人", "対象": "人甲", "項目": "出の時刻が読めない",
         "適用": {"単位": "日付", "開始": "2099-01-01", "終了": "2099-01-01"}}
    q = qa.問い("Q-作り物の日", "901", "2099-02", "2099-02-01", "作り物の日の確認", "", qa.答えた,
               仕事="締め", 月ごと="毎月", 確認範囲=qa.確認範囲の字([s]))
    a = qa.答え(q.鍵, "出勤は09:00", "2099-02-01", "答えの原本/作り物の日.txt")
    f = qa.振り分け(q.鍵, "901", "人甲", "確定した勤怠の日", s["項目"], "2099-01-01", "2099-02",
                   原本リンク=a.原本リンク, 適用する確認範囲=q.確認範囲)
    t = qa.表([q], [a], [f])
    day = {"会社": "作り物", "支給月": "2099-02", "NO": "人甲", "日付": "2099-01-01", "日の種類": "勤務",
           "読み取りの確かめ": "確認済", "直した訳": "問い:" + q.鍵, "時刻の無い休憩": "0"}
    segment = {"会社": "作り物", "支給月": "2099-02", "NO": "人甲", "日付": "2099-01-01",
               "区間の番号": "1", "区間の種別": "労働", "始め": "09:00", "終わり": "17:00"}
    days, segments = [day], [segment]
    def qaを書く():
        for tab, xs in (("問い", t.問いたち), ("答え", t.答えたち), ("振り分け", t.振り分けたち)):
            d.表へ書く(qid, drive口.範囲(qa.Driveのタブ(tab), "A1"), [qa.見出し(tab), *[qa._行の値(tab, x) for x in xs]])
    def 台帳を書く():
        for k, xs in zip(tabs, (days, segments)):
            h = 型の口.見出し(型の口.名("台帳"), k)
            d.格子を広げる(bid, names[k], 100, len(h))
            d.表へ書く(bid, drive口.範囲(names[k], "A1"), [h, *[[r.get(c, "") for c in h] for r in xs]])
    qaを書く()
    台帳を書く()
    result = {"確定した勤怠": days, "確定した勤怠の区間": segments, "採用した日の答え": [
        {"問いの鍵": f.鍵, "原本リンク": f.原本リンク, "対象": f.対象, "確認範囲": [s],
         "日付": [day["日付"]], "型付きの答え": {"時刻": {"出": "09:00"}}}]}
    expected = 書.期待する勤怠を作る([f], [q], result, "2099-02", 答えたち=[a])
    inputs = {"対象の鍵": ["人甲"], "勤怠対象の鍵": ["人甲"], "読めない": [], "置き場": p,
              "人の版": {"人甲": "作り物の入力"}, "勤怠の版": {"人甲": "作り物の勤怠"},
              "文脈": {"期間の始め": "2099-01-01", "期間の終わり": "2099-01-31"},
              "この月の台帳": {"確定した勤怠": days, "確定した勤怠の区間": segments}}
    monkeypatch.setattr(月, "入力の根拠", lambda *_: deepcopy(inputs))
    for name in ("月を回す", "月を締める", "読んだままの勤怠を作る", "答えを確定した勤怠へ"):
        monkeypatch.setattr(月次, name, lambda *a, **kw: pytest.fail("同期・読戻しから勤怠生成や計算を呼んだ"))
    def 状態を読む():
        return 月.行を読む(d, p, "209902", "月")
    def 証拠を読む():
        return 月._根拠を読む(状態を読む(), 口=d, 置き場=p, 支給年月="209902", 回="月")
    return SimpleNamespace(d=d, p=p, t=t, qid=qid, bid=bid, day=day, segment=segment, days=days, segments=segments,
                           inputs=inputs, expected=expected,
                           qaを書く=qaを書く, 台帳を書く=台帳を書く, 状態を読む=状態を読む, 証拠を読む=証拠を読む)


def test_実読戻しで保存した日の回答を同期だけで保ち区間変更を失効させる(日の回答の場):
    from 月次 import 反映済みを照らす as 反映, 月の表 as 月
    x = 日の回答の場
    code, out = 反映.照らして当てる(x.d, x.p, "2099-02-02", 支給月="2099-02", 期待する勤怠=x.expected)
    assert code == 0, out
    assert x.状態を読む()["回答・設定反映"] == "完了"
    e = x.証拠を読む()
    assert len(e["日の回答の反映根拠"]) == 1
    assert "期待する勤怠" not in e
    assert all("日" not in p and "区間" not in p and p["読戻しの証"] for p in e["日の回答の反映根拠"].values())
    月.状態を更新する(x.d, x.p, "209902", "月")
    assert x.状態を読む()["回答・設定反映"] == "完了"
    x.segment["終わり"] = "18:00"
    x.台帳を書く()
    月.状態を更新する(x.d, x.p, "209902", "月")
    assert x.状態を読む()["回答・設定反映"] == "要再処理"


def test_日回答の同じ原本URLの本文変更と手組み証拠は完了に戻さない(日の回答の場):
    from 月次 import 反映済みを照らす as 反映, 月の表 as 月
    x = 日の回答の場
    assert 反映.照らして当てる(x.d, x.p, "2099-02-02", 支給月="2099-02", 期待する勤怠=x.expected)[0] == 0
    saved = {"日の回答の反映根拠": x.証拠を読む()["日の回答の反映根拠"]}
    fake = deepcopy(saved)
    next(iter(fake["日の回答の反映根拠"].values()))["読戻しの証"] = "0" * 64
    with pytest.raises(ValueError, match="一致しない"):
        月.保存した根拠を照らす(x.d, x.p, "209902", "月", fake)
    x.t.答えたち[0] = replace(x.t.答えたち[0], 回答="出勤は10:00")
    x.t.振り分けたち[0] = replace(x.t.振り分けたち[0], 反映済み=True)
    x.qaを書く()
    月.状態を更新する(x.d, x.p, "209902", "月")
    assert x.状態を読む()["回答・設定反映"] == "要再処理"
    with pytest.raises(ValueError, match="原文"):
        根拠.日の回答の根拠を組む(x.d, x.p, "209902", x.expected)


def test_手組み期待勤怠を実物一致だけで検証済み根拠へ昇格しない(日の回答の場):
    x = 日の回答の場
    hand = deepcopy(x.expected)
    hand[0].pop("期待勤怠の証")
    with pytest.raises(ValueError, match="正規に組んだ"):
        根拠.日の回答の根拠を組む(x.d, x.p, "209902", hand)
    changed = deepcopy(x.expected)
    changed[0]["区間"][0]["終わり"] = "18:00"
    x.segment["終わり"] = "18:00"
    x.台帳を書く()
    with pytest.raises(ValueError, match="正規に組んだ"):
        根拠.日の回答の根拠を組む(x.d, x.p, "209902", changed)


def test_日の回答の別人の部分反映は先に済んだ人の証拠を消さない(日の回答の場):
    from 月次 import 反映済みを照らす as 反映, 答えの書き戻し as 書
    x = 日の回答の場
    assert 反映.照らして当てる(x.d, x.p, "2099-02-02", 支給月="2099-02", 期待する勤怠=x.expected)[0] == 0
    before = deepcopy(x.証拠を読む()["日の回答の反映根拠"])
    s = {**qa.確認範囲を読む(x.t.問いたち[0].確認範囲)[0], "対象": "人乙"}
    q = replace(x.t.問いたち[0], 確認範囲=qa.確認範囲の字([*qa.確認範囲を読む(x.t.問いたち[0].確認範囲), s]))
    a = qa.答え(q.鍵, "もう一人も09:00", "2099-02-02", "答えの原本/作り物の別人.txt")
    f = replace(x.t.振り分けたち[0], 対象="人乙", 原本リンク=a.原本リンク, 適用する確認範囲=qa.確認範囲の字([s]))
    x.t.問いたち[0] = q
    x.t.答えたち.append(a)
    x.t.振り分けたち[:] = [replace(x.t.振り分けたち[0], 反映済み=True), f]
    x.days.append({**x.day, "NO": "人乙"})
    x.segments.append({**x.segment, "NO": "人乙"})
    x.inputs["対象の鍵"].append("人乙")
    x.qaを書く()
    x.台帳を書く()
    result = {"確定した勤怠": x.days, "確定した勤怠の区間": x.segments, "採用した日の答え": [
        {"問いの鍵": f.鍵, "原本リンク": f.原本リンク, "対象": f.対象, "確認範囲": [s],
         "日付": [x.day["日付"]], "型付きの答え": {"時刻": {"出": "09:00"}}}]}
    expected = 書.期待する勤怠を作る([f], [q], result, "2099-02", 答えたち=[a])
    assert 反映.照らして当てる(x.d, x.p, "2099-02-03", 支給月="2099-02", 期待する勤怠=expected)[0] == 0
    after = x.証拠を読む()["日の回答の反映根拠"]
    assert len(after) == 2 and all(after[k] == v for k, v in before.items())
    assert x.状態を読む()["回答・設定反映"] == "完了"


def test_全角顧客IDの当月指示は正本の実物辞書の鍵へそろえて照合する(日の回答の場):
    import drive口
    from 初期設定 import 型の口
    x = 日の回答の場
    s = {"段": "人", "対象": "人甲", "項目": "立替", "適用": {"単位": "支給月", "開始": "2099-02", "終了": "2099-02"}}
    q = replace(x.t.問いたち[0], 顧客ID="　９０１ ", 仕事="計算", 確認範囲=qa.確認範囲の字([s]))
    a = replace(x.t.答えたち[0], 回答="7")
    f = replace(x.t.振り分けたち[0], 顧客ID=" ９０１　", 反映先="台帳/その月だけの指示", 何を="立替", 値="7",
                反映済み=True, 適用する確認範囲=q.確認範囲)
    x.t.問いたち[:], x.t.答えたち[:], x.t.振り分けたち[:] = [q], [a], [f]
    x.qaを書く()
    tab = 型の口.タブの名(型の口.名("台帳"), "その月だけの指示")
    x.d.タブを足す(x.bid, [tab])
    h = ["会社", "支給月", "NO", "項目", "値", "問いの番号"]
    x.d.表へ書く(x.bid, drive口.範囲(tab, "A1"), [h, ["作り物", "2099-02", "人甲", "立替", "7", f.鍵]])
    e = 根拠.問いを読む(x.d, x.p, "209902", {}, x.inputs)
    assert 状態.評価する(e)["回答・設定反映"] == "完了"


def test_当月に聞いた日別回答でも現在の勤怠期間外なら残件に数えない(日の回答の場):
    x = 日の回答の場
    s = {"段": "人", "対象": "人甲", "項目": "出の時刻が読めない", "適用": {"単位": "日付", "開始": "2099-03-01"}}
    x.t.問いたち[0] = replace(x.t.問いたち[0], 確認範囲=qa.確認範囲の字([s]))
    x.t.振り分けたち[0] = replace(x.t.振り分けたち[0], 値="2099-03-01", 適用する確認範囲=qa.確認範囲の字([s]))
    x.qaを書く()
    e = 根拠.問いを読む(x.d, x.p, "209902", {"質問の評価済み": ["作り物の当月原本評価"], "質問評価が現在": True}, x.inputs)
    assert 状態.評価する(e)["回答・設定反映"] == "不要"


def test_起きた時の確認は正本の日別観測を渡し未発生と未観測を分ける(日の回答の場):
    x = 日の回答の場
    s = {"段": "人", "対象": "人甲", "項目": "時間.休憩の出し方", "場面": "土曜に6時間を超える日",
         "適用": {"単位": "継続", "開始": "2099-02"}}
    q = replace(x.t.問いたち[0], 確認範囲=qa.確認範囲の字([s]))
    f = replace(x.t.振り分けたち[0], 反映先=qa.反映しない, 何を=s["項目"], 値=qa.起きた時に確かめる,
                適用する確認範囲=q.確認範囲)
    x.t.問いたち[0], x.t.振り分けたち[0] = q, f
    x.qaを書く()
    evaluation = {"質問の評価済み": ["作り物の当月原本評価"], "質問評価が現在": True}
    e = 根拠.問いを読む(x.d, x.p, "209902", evaluation, x.inputs)
    assert 状態.評価する(e)["回答・設定反映"] == "不要"
    x.inputs["この月の台帳"] = {}
    e = 根拠.問いを読む(x.d, x.p, "209902", evaluation, x.inputs)
    assert 状態.評価する(e)["回答・設定反映"] != "不要"


@pytest.mark.parametrize("例外", [OSError, KeyboardInterrupt])
def test_済印保存後の証拠読取中断は署名付き期待から同期だけ再開する(日の回答の場, monkeypatch, 例外):
    from 月次 import 反映済みを照らす as 反映, 月の表 as 月
    x = 日の回答の場
    build = 根拠.日の回答の根拠を組む
    def 中断(*a, **kw):
        raise 例外("作り物の証拠読取中断")
    monkeypatch.setattr(根拠, "日の回答の根拠を組む", 中断)
    code, out = 反映.照らして当てる(x.d, x.p, "2099-02-02", 支給月="2099-02", 期待する勤怠=x.expected)
    assert code == 2 and out["結果保存"] == "完了", out
    assert out["保存した日の回答"]["期待する勤怠"][0]["期待勤怠の証"]
    assert 反映.質問と回答を読む(x.d, x.p).振り分けたち[0].反映済み
    monkeypatch.setattr(根拠, "日の回答の根拠を組む", build)
    before = deepcopy(x.d.物[x.bid])
    facts = 月.保存した日の回答を照らす(x.d, x.p, "209902", "月", out)
    月.状態を更新する(x.d, x.p, "209902", "月", 事実=facts)
    assert x.状態を読む()["回答・設定反映"] == "完了"
    assert x.d.物[x.bid] == before
    again = 月.保存した日の回答を照らす(x.d, x.p, "209902", "月", out)
    assert again == facts
    月.状態を更新する(x.d, x.p, "209902", "月", 事実=again)
    assert len(x.証拠を読む()["反映した記録"]) == 1


@pytest.mark.parametrize("止まる所", ["読戻しの上限", "済印の一部保存", "済印保存後の証拠読取"])
def test_勤怠保存後の読戻しがエラーを返しても既存の復旧情報と署名付き期待を保つ(
        日の回答の場, monkeypatch, capsys, 止まる所):
    import io
    import json
    import sys
    import drive口
    from drive口 import 置き場
    from 初期設定 import 型の口
    from 月次 import 答えを確定した勤怠へ書く as 命, 反映済みを照らす as 反映
    from 月次 import 答えの書き戻し as 書, 月の表 as 月
    x = 日の回答の場
    if 止まる所 == "済印の一部保存":
        s = {**qa.確認範囲を読む(x.t.問いたち[0].確認範囲)[0], "対象": "人乙"}
        q = replace(x.t.問いたち[0], 鍵="Q-作り物の別人", 確認範囲=qa.確認範囲の字([s]))
        a = replace(x.t.答えたち[0], 鍵=q.鍵, 原本リンク="答えの原本/作り物の別人.txt")
        f = replace(x.t.振り分けたち[0], 鍵=q.鍵, 対象="人乙", 原本リンク=a.原本リンク,
                    適用する確認範囲=q.確認範囲)
        x.t.問いたち.append(q)
        x.t.答えたち.append(a)
        x.t.振り分けたち.append(f)
        x.days.append({**x.day, "NO": "人乙", "直した訳": "問い:" + q.鍵})
        x.segments.append({**x.segment, "NO": "人乙"})
        x.inputs["対象の鍵"].append("人乙")
        x.qaを書く()
        x.台帳を書く()
        result = {"確定した勤怠": x.days, "確定した勤怠の区間": x.segments, "採用した日の答え": [
            {"問いの鍵": f.鍵, "原本リンク": f.原本リンク, "対象": f.対象, "確認範囲": [s],
             "日付": [x.day["日付"]], "型付きの答え": {"時刻": {"出": "09:00"}}}]}
        x.expected += 書.期待する勤怠を作る([f], [q], result, "2099-02", 答えたち=[a])

    # 原本からの再生成はこの試験の外。正規に組んだ期待を渡し、保存と読戻しは実際の命令を通す。
    x.p[型の口.タブの本(型の口.名("マスタ"), "社員")] = x.p["管理表"]
    monkeypatch.setattr(置き場, "マスタを読む", lambda *args: [])
    monkeypatch.setattr(命, "_組んだ原本たちを読む", lambda *args, **kw: [("作り物の原本", {"台帳の名": "台帳_2099"})])
    monkeypatch.setattr(命.出す口, "_台帳を読む", lambda *args: {})
    h = 型の口.見出し(型の口.名("台帳"), "確定した勤怠")
    cell = qa.列の字(h.index("時刻の無い休憩") + 1) + "2"
    tab = 型の口.タブの名(型の口.名("台帳"), "確定した勤怠")
    x.d.表へ書く(x.bid, drive口.範囲(tab, cell), [["1"]])
    plan = {"書く手順": [{"する": "値を書く", "ファイル": "台帳_2099", "タブ": "確定した勤怠",
                           "範囲": cell, "値": [["0"]], "書き方": "RAW"}], "期待する勤怠": x.expected}
    monkeypatch.setattr(命, "_今の原本で組む", lambda *args: (plan, []))
    monkeypatch.setitem(sys.modules, "月次_反映済みを照らす", 反映)
    read, write, update = 反映.質問と回答を読む, x.d.表へ書く, 月.状態を更新する
    build = 根拠.日の回答の根拠を組む
    writes, partial = [], False
    def 読む(*args):
        if 止まる所 == "読戻しの上限":
            raise drive口.上限("作り物の読戻し")
        return read(*args)
    def 保存(fid, area, values, **kw):
        nonlocal partial
        if fid == x.qid:
            writes.append(area)
            if 止まる所 == "済印の一部保存" and len(writes) == 2:
                partial = True
                raise OSError("作り物の2件目の済印保存失敗")
        return write(fid, area, values, **kw)
    def 同期(*args, **kw):
        if partial:
            raise OSError("作り物の一部保存後の管理表読取失敗")
        return update(*args, **kw)
    def 根拠を組む(*args, **kw):
        if 止まる所 == "済印保存後の証拠読取" and writes:
            raise OSError("作り物の済印保存後の証拠読取失敗")
        return build(*args, **kw)
    monkeypatch.setattr(反映, "質問と回答を読む", 読む)
    monkeypatch.setattr(x.d, "表へ書く", 保存)
    monkeypatch.setattr(月, "状態を更新する", 同期)
    monkeypatch.setattr(根拠, "日の回答の根拠を組む", 根拠を組む)
    inner, reflect = {}, 反映.照らして当てる
    def 照らす(*args, **kw):
        code, out = reflect(*args, **kw)
        inner.update(deepcopy(out))
        return code, out
    monkeypatch.setattr(反映, "照らして当てる", 照らす)
    code, out = 命.書く(x.d, x.p, "2099-02", 今日="2099-02-02")
    assert code == 2 and out["回答の読戻し"] == "未完了", out
    assert out["保存した日の回答"]["期待する勤怠"] == x.expected
    assert x.d.表を読む(x.bid, drive口.範囲(tab, cell))[0][0] == "0"
    assert len(out["当てた"]) == 1 + len(inner["当てた"])
    assert out["残りの手順"] == inner["残りの手順"]
    if 止まる所 == "済印の一部保存":
        assert len(inner["当てた"]) == 1 and len(inner["残りの手順"]) == 1
        assert out["保存した日の回答"] == inner["保存した日の回答"]
        assert out["再開"].startswith("月次/反映済みを照らす.py --保存した日の回答")
        assert out["結果保存"] == inner["結果保存"]
        assert [f.反映済み for f in read(x.d, x.p).振り分けたち] == [True, False]
    elif 止まる所 == "済印保存後の証拠読取":
        assert inner["残りの手順"] == []
        assert out["保存した日の回答"] == inner["保存した日の回答"]
        assert out["再開"] == inner["再開"]
        assert out["再開"].startswith("月次/月の表.py 同期 --保存した日の回答")
        assert all(f.反映済み for f in read(x.d, x.p).振り分けたち)
    else:
        assert "保存した日の回答" not in inner
        assert "--保存した日の回答" in out["再開"]

    monkeypatch.setattr(反映, "質問と回答を読む", read)
    monkeypatch.setattr(x.d, "表へ書く", write)
    monkeypatch.setattr(月, "状態を更新する", update)
    monkeypatch.setattr(根拠, "日の回答の根拠を組む", build)
    monkeypatch.setattr(drive口, "開く", lambda **kw: x.d)
    monkeypatch.setattr(置き場, "会社の置き場", lambda *args: x.p)
    before = deepcopy(x.d.物[x.bid])
    monkeypatch.setattr(sys, "stdin", io.StringIO(json.dumps(out, ensure_ascii=False)))
    code = (月.main(["同期", "--保存した日の回答", "--会社", "901", "--支給年月", "209902", "--根", "作り物の根"])
            if 止まる所 == "済印保存後の証拠読取" else
            反映.main(["--保存した日の回答", "--会社", "901", "--根", "作り物の根", "--今日", "2099-02-02"]))
    assert code == 0
    resumed = json.loads(capsys.readouterr().out)
    if 止まる所 == "済印保存後の証拠読取":
        assert resumed["管理表更新完了"] is True, resumed
    else:
        assert resumed["管理表更新"] == "完了", resumed
    assert x.状態を読む()["回答・設定反映"] == "完了"
    assert all(f.反映済み for f in read(x.d, x.p).振り分けたち)
    assert x.d.物[x.bid] == before


@pytest.mark.parametrize("済印前", [False, True])
def test_署名付き日の回答の再開CLIは必要な読戻しだけ行い再送で業務を重ねない(日の回答の場, monkeypatch, capsys, 済印前):
    import io
    import json
    import sys
    import drive口
    from drive口 import 置き場
    from 月次 import 反映済みを照らす as 反映, 月の表 as 月
    x = 日の回答の場
    payload = 月.日の回答の再開入力(x.p, "209902", "月", x.expected)
    if not 済印前:
        x.t.振り分けたち[0] = replace(x.t.振り分けたち[0], 反映済み=True)
        x.qaを書く()
    monkeypatch.setattr(drive口, "開く", lambda **kw: x.d)
    monkeypatch.setattr(置き場, "会社の置き場", lambda *args: x.p)
    before = deepcopy(x.d.物[x.bid])
    for _ in range(2):
        monkeypatch.setattr(sys, "stdin", io.StringIO(json.dumps({"保存した日の回答": payload}, ensure_ascii=False)))
        code = (反映.main(["--保存した日の回答", "--会社", "901", "--根", "作り物の根", "--今日", "2099-02-02"])
                if 済印前 else 月.main(["同期", "--保存した日の回答", "--会社", "901", "--支給年月", "209902", "--根", "作り物の根"]))
        returned = json.loads(capsys.readouterr().out)
        assert code == 0, returned
        assert x.状態を読む()["回答・設定反映"] == "完了"
        assert x.d.物[x.bid] == before
    assert len(x.証拠を読む()["反映した記録"]) == 1


def test_日の回答の再開CLIは形が違うJSONも未完了を返す(日の回答の場, monkeypatch, capsys):
    import io
    import json
    import sys
    import drive口
    from drive口 import 置き場
    from 月次 import 月の表 as 月
    x = 日の回答の場
    monkeypatch.setattr(drive口, "開く", lambda **kw: x.d)
    monkeypatch.setattr(置き場, "会社の置き場", lambda *args: x.p)
    monkeypatch.setattr(sys, "stdin", io.StringIO("[]"))
    before = deepcopy(x.d.物)
    assert 月.main(["同期", "--保存した日の回答", "--会社", "901", "--支給年月", "209902", "--根", "作り物の根"]) == 2
    assert json.loads(capsys.readouterr().out)["管理表更新完了"] is False
    assert x.d.物 == before


def test_現在の入力に合う他人の完了数は失効した人と分けて残す():
    前 = {"工程": {"給与計算": {"対象": 2, "完了": 2, "確認済み": True, "根拠": ["作り物の結果"],
         "対象の鍵": ["人甲", "人乙"], "完了の鍵": ["人甲", "人乙"], "完了の人の版": {"人甲": "甲", "人乙": "旧乙"}}}}
    今 = {"対象の鍵": ["人甲", "人乙"], "人の版": {"人甲": "甲", "人乙": "新乙"}, "勤怠対象の鍵": [], "勤怠の版": {}}
    後 = 根拠.保存済みを照らす(前, 今)
    assert 後["工程"]["給与計算"]["完了"] == 1
    assert 状態.評価する(後)["給与計算"] == "要再処理"
    assert "給与計算: 1/2人" in 状態.評価する(後)["対象と完了数"]


def test_対象を読めなかった残りは0人の不要にしない():
    今 = {"対象の鍵": [], "人の版": {}, "勤怠対象の鍵": [], "勤怠の版": {}, "読めない": ["作り物の読取失敗"]}
    後 = 根拠.保存済みを照らす({}, 今)
    結果 = 状態.評価する(後)
    assert 結果["給与計算"] == 結果["勤怠集計・確定"] == "記録未確認"


def test_旧締め印だけでは現在の勤怠確定の証拠にはしない():
    今 = {"対象の鍵": ["人甲"], "人の版": {"人甲": "甲"}, "勤怠対象の鍵": ["人甲"], "勤怠の版": {"人甲": "勤怠甲"},
         "この月の台帳": {"締まった勤怠": [{"NO": "人甲", "締めの状態": "締めた"}]}}
    assert 状態.評価する(根拠.保存済みを照らす({}, 今))["勤怠集計・確定"] == "記録未確認"


@pytest.fixture
def 入力の小さな口(monkeypatch):
    """人の意味の分離を試すため、入出力だけを差し替える。集計・給与・有給は呼べない。"""
    import 月次
    from drive口 import 置き場
    from 出口 import 出す, 形
    from 芯.計算 import 暦
    from 芯.集計 import 法の線の橋
    masters = {"社員": [{"会社": "作り物", "NO": "人甲", "氏名": "作り物の甲", "人.区分": "社員"},
                         {"会社": "作り物", "NO": "人乙", "氏名": "作り物の乙", "人.区分": "社員"}],
               "対応表": [], "支給控除の項目": []}
    rules = {("作り物", no): {"人.区分": "社員", "人.入社日": "2090-01-01", "支払.支給日": "25", "支払.支給日が休日": "前倒し",
              "時間.週の起算": "日", "時間.日の所定": "8", "出口.時間の書き方": "60進", "時間.暦": {"会社の休み": []}}
             for no in ("人甲", "人乙")}
    r = {"決まり": rules, "人": {k: {} for k in rules}, "入力": {}, "人の休日": {}, "仮の値": []}
    rows = {"確定した勤怠": [{"会社": "作り物", "支給月": "2099-02", "NO": no,
             "日付": "2099-01-01", "日の種類": "勤務", "所定の始業": "9:00"} for no in ("人甲", "人乙")],
            "確定した勤怠の区間": [], "読んだままの勤怠": [], "読んだままの勤怠の区間": [],
            "月の数字の口": [], "締まった勤怠": [], "その月だけの指示": []}
    ctx = {"期間の始め": "2099-01-01", "期間の終わり": "2099-01-31", "休日": set(), "人の休日": {}, "勤怠を取らない人": []}
    shape = {"名": "作り物", "鍵の欄": "番号", "氏名の欄": "名前", "文字コード": "utf-8", "委託も取り込む": False}
    class 口:
        def タブを並べる(self, id):
            return list(rows)
        def 字を読む(self, id):
            return "作り物の事務所のルール"
    def grids():
        out = {}
        for k, xs in rows.items():
            h = list(dict.fromkeys(["会社", "支給月", "NO", *(c for x in xs for c in x)]))
            out[k] = [h, *[[x.get(c, "") for c in h] for x in xs]]
        return out
    monkeypatch.setattr(根拠.型の口, "マスタのタブたち", lambda: list(masters))
    monkeypatch.setattr(置き場, "マスタを読む", lambda _口, _p, t: deepcopy(masters[t]))
    monkeypatch.setattr(出す, "_台帳を読む", lambda _口, _id, 要る, *_: {k: g for k, g in grids().items() if k in 要る})
    monkeypatch.setattr(月次, "入口の文脈を組む", lambda *a, **k: (None, {"文脈": deepcopy(ctx)}, deepcopy(r), {"月の変動": []}))
    monkeypatch.setattr(月次.繋, "給与の期間", lambda *a: (date(2099, 1, 1), date(2099, 1, 31), "翌月", False))
    monkeypatch.setattr(月次.繋, "期間の外の人", lambda *a: {})
    monkeypatch.setattr(法の線の橋, "法の線を引く", lambda *a, **k: {"値": {"作り物の線": "1"}})
    monkeypatch.setattr(暦, "支給日", lambda *a, **k: date(2099, 2, 25))
    monkeypatch.setattr(根拠, "_給与の法の元", lambda *a, **k: {})
    monkeypatch.setattr(形, "形をmdから読む", lambda *a: deepcopy(shape))
    monkeypatch.setattr(根拠, "_有給の成果物の元", lambda *a: ([], {}, {}))
    for 名 in ("集計する", "計算する", "賞与を計算する", "月を回す"):
        monkeypatch.setattr(月次, 名, lambda *a, **k: pytest.fail("入力の同期から集計・給与を実行した"))
    monkeypatch.setattr(月次.有給, "管理表", lambda *a, **k: pytest.fail("入力の同期から有給を集計した"))
    p = {"会社": "作り物", "顧客ID": "901", "台帳": "作り物の台帳", "事務所のルール": "作り物の規則"}
    return 口(), p, masters, r, rows, ctx, shape


def _入力(場, 回="月"):
    return 根拠.入力を読む(場[0], 場[1], "209902", 回)


def test_氏名と出力形式は給与を戻さず成果物だけ失効する(入力の小さな口):
    場 = 入力の小さな口
    a = _入力(場)
    assert not a["読めない"] and not a["人の読めない"] and not a["勤怠の読めない"], a
    assert set(a["人の版"]) == {"人甲", "人乙"}
    場[2]["社員"][0]["氏名"] = "作り物の改名後"
    b = _入力(場)
    assert a["人の版"] == b["人の版"]
    assert a["成果物の人の版"]["取り込み"]["人甲"] != b["成果物の人の版"]["取り込み"]["人甲"]
    assert a["成果物の人の版"]["取り込み"]["人乙"] == b["成果物の人の版"]["取り込み"]["人乙"]
    場[6]["後ろの欄"] = ["一", "二"]
    c = _入力(場)
    場[6]["後ろの欄"].reverse()
    d = _入力(場)
    assert c["人の版"] == d["人の版"]
    assert c["成果物の版"]["取り込み"] != d["成果物の版"]["取り込み"]
    assert c["成果物の版"]["支給控除一覧_雇用"] == d["成果物の版"]["支給控除一覧_雇用"]


def test_写し列と行順と未来の勤怠と休日は現在版を変えない(入力の小さな口):
    場 = 入力の小さな口
    a = _入力(場)
    場[4]["確定した勤怠"].reverse()
    for row in 場[4]["確定した勤怠"]:
        row["労働の合計"] = "8:00"
        row["休憩の合計"] = "1:00"
        row["パックの版"] = "作り物の新しい版"
    場[4]["確定した勤怠"].append({"会社": "作り物", "支給月": "2099-03", "NO": "人甲", "日付": "2099-02-01", "日の種類": "欠勤"})
    場[3]["決まり"][("作り物", "人甲")]["時間.暦"]["会社の休み"] = ["2099-03-01"]
    b = _入力(場)
    assert a["勤怠の版"] == b["勤怠の版"]
    assert a["人の版"] == b["人の版"]


def test_一人の当月変更だけがその人の勤怠と給与を失効させる(入力の小さな口):
    場 = 入力の小さな口
    a = _入力(場)
    場[4]["確定した勤怠"][0]["所定の始業"] = "10:00"
    b = _入力(場)
    assert a["勤怠の版"]["人甲"] != b["勤怠の版"]["人甲"]
    assert a["人の版"]["人甲"] != b["人の版"]["人甲"]
    assert a["人の版"]["人乙"] == b["人の版"]["人乙"]


def test_一人の過去依存が読めなくても他人の証拠は作る(入力の小さな口, monkeypatch):
    場 = 入力の小さな口
    元 = 根拠._前の勤怠の元
    def 前(会社, no, *a):
        if no == "人甲":
            raise ValueError("作り物の前の年が読めない")
        return 元(会社, no, *a)
    monkeypatch.setattr(根拠, "_前の勤怠の元", 前)
    out = _入力(場)
    assert not out["読めない"]
    assert set(out["人の版"]) == set(out["勤怠の版"]) == {"人乙"}
    assert set(out["人の読めない"]) == set(out["勤怠の読めない"]) == {"人甲"}


def test_仮の勤怠期間を管理表の確定した期間にしない(入力の小さな口, monkeypatch):
    import 月次
    def 仮(月, 会社, r, 知らせ):
        知らせ.append("作り物の締め日未確認")
        return date(2099, 1, 1), date(2099, 1, 31), "翌月", False
    monkeypatch.setattr(月次.繋, "給与の期間", 仮)
    out = _入力(入力の小さな口)
    assert out["対象の鍵"] is None and out["読めない"]
    assert "勤怠期間開始" not in out and "勤怠期間終了" not in out


def test_賞与は給与の勤怠期間や過去年台帳を読まず支給一覧の人だけを対象にする(入力の小さな口, monkeypatch):
    import 月次
    場 = 入力の小さな口
    場[4]["賞与の支給一覧"] = [{"会社": "作り物", "支給月": "2099.02支給", "NO": "人甲"}]
    def しない(*a, **k):
        pytest.fail("賞与の入力同期が勤怠期間・有給の元を要求した")
    monkeypatch.setattr(月次, "入口の文脈を組む", しない)
    monkeypatch.setattr(月次.繋, "給与の期間", しない)
    monkeypatch.setattr(根拠, "_前の勤怠の元", しない)
    monkeypatch.setattr(根拠, "_有給の成果物の元", しない)
    monkeypatch.setattr(月次, "_タブと対応表", lambda *a: ({}, []))
    monkeypatch.setattr(月次.段, "解く", lambda *a, **k: deepcopy(場[3]))
    def 支給一覧(g, c, ym):
        assert ym == "2099.02支給"
        return {"支給一覧": [{"会社": c, "NO": "人甲", "額": 10}], "支給日": "2099-02-20",
                "賞与の引数": {"前月の課税対象額": {(c, "人甲"): 5}, "前の標準賞与額": {(c, "人甲"): 0}, "計算期間": {}}}
    monkeypatch.setattr(月次, "賞与の元を読む", 支給一覧)
    a = _入力(場, "賞与")
    assert a["対象の鍵"] == ["人甲"] and a["勤怠対象の鍵"] == []
    assert a["支給日"] == "2099-02-20" and "勤怠期間開始" not in a
    assert not a["読めない"] and set(a["人の版"]) == {"人甲"}, a
    場[3]["決まり"][("作り物", "人甲")]["時間.日の所定"] = "7"
    場[3]["決まり"][("作り物", "人甲")]["支払.支給日"] = "28"
    assert a["人の版"] == _入力(場, "賞与")["人の版"]


def test_前の境界は同じ人の週に届く日だけを参照する():
    始め = date(2099, 3, 3)
    規則 = {"時間.週の起算": "日"}
    下 = 根拠._前の境界(規則, 始め)
    前 = [{"会社": "作り物", "NO": "人甲", "支給月": "2099-02", "日付": str(始め - timedelta(days=1)), "日の種類": "勤務"},
          {"会社": "作り物", "NO": "人乙", "支給月": "2099-02", "日付": str(始め - timedelta(days=1)), "日の種類": "欠勤"},
          {"会社": "作り物", "NO": "人甲", "支給月": "2099-02", "日付": str(下 - timedelta(days=1)), "日の種類": "勤務"}]
    年 = {"確定した勤怠": 前, "確定した勤怠の区間": []}
    a = 根拠._前の勤怠の元("作り物", "人甲", "2099-03", 規則, 始め, lambda ym: 年)
    assert len(a["確定した勤怠"]) == 1
    前[1]["日の種類"] = 前[2]["日の種類"] = "休暇"
    assert a == 根拠._前の勤怠の元("作り物", "人甲", "2099-03", 規則, 始め, lambda ym: 年)
    前[0]["日の種類"] = "休日"
    assert a != 根拠._前の勤怠の元("作り物", "人甲", "2099-03", 規則, 始め, lambda ym: 年)


def test_平均賃金は前3月の確かな記録だけを参照し移行元は締めを要求しない():
    rows = [{"会社": "作り物", "NO": "人甲", "支給月": f"2099-{m:02d}", "賃金総額": str(m), "暦日数": "1",
             "日給時給の分の総額": "0", "労働日数": "1", "記録の元": "移行", "元の仮": ""} for m in range(1, 7)]
    読む年 = lambda ym: {"平均賃金の元": rows}
    解く = lambda ym: (None, None, None, date.fromisoformat(ym + "-01"), date.fromisoformat(ym + "-28"))
    a = 根拠._平均賃金の元("作り物", "人甲", "2099-05", {}, 読む年, 解く)
    assert {x["支給月"] for x in a} == {"2099-02", "2099-03", "2099-04"}
    rows[0]["賃金総額"] = rows[5]["賃金総額"] = "99"
    assert a == 根拠._平均賃金の元("作り物", "人甲", "2099-05", {}, 読む年, 解く)
    rows[2]["賃金総額"] = "2"
    assert a != 根拠._平均賃金の元("作り物", "人甲", "2099-05", {}, 読む年, 解く)
    rows[2]["記録の元"] = "計算"
    with pytest.raises(ValueError, match="締めが未確認"):
        根拠._平均賃金の元("作り物", "人甲", "2099-05", {}, 読む年, 解く)


def test_平均賃金の明答と使わない人は過去3月を要求しない():
    規則 = {"有給.1日の賃金": "平均賃金", "項目.行": [{"単価の元": "平均賃金", "数量の元": "勤怠の数:休業"}]}
    assert not 根拠._平均賃金を参照する(規則, {}, {}, [], [])
    assert 根拠._平均賃金を参照する(規則, {}, {}, [{"休暇の種類": "年休"}], [])
    assert not 根拠._平均賃金を参照する(規則, {}, {"平均賃金.日額": "0"}, [{"休暇の種類": "年休"}], [])


def test_フレックスは当時の決まりと清算内の過去月だけを参照する():
    規則 = {"時間.制度": "フレックス", "時間.週の起算": "日",
           "時間.フレックスの清算期間": {"起算日": "2099-02-01", "終わりの日": "2099-04-30"}}
    台 = {"確定した勤怠": [{"会社": "作り物", "NO": "人甲", "支給月": f"2099-0{m}", "日付": f"2099-0{m}-01", "日の種類": "勤務"} for m in (1, 2, 3)],
         "締まった勤怠": [{"会社": "作り物", "NO": "人甲", "支給月": f"2099-0{m}", "締めの状態": "締めた"} for m in (1, 2, 3)]}
    d = deepcopy(規則)
    解く = lambda ym: ({("作り物", "人甲"): d}, {}, {}, date.fromisoformat(ym + "-01"), date.fromisoformat(ym + "-28"))
    線 = {"見張り": {"時間.フレックスの清算の月の上限": 3}}
    a = 根拠._フレックスの元("作り物", "人甲", "2099-04", 規則, date(2099, 4, 1), 線, lambda ym: 台, 解く)
    assert {x["支給月"] for x in a} == {"2099-02", "2099-03"}
    台["確定した勤怠"][0]["日の種類"] = "休日"
    assert a == 根拠._フレックスの元("作り物", "人甲", "2099-04", 規則, date(2099, 4, 1), 線, lambda ym: 台, 解く)
    d["時間.日の所定"] = "7"
    assert a != 根拠._フレックスの元("作り物", "人甲", "2099-04", 規則, date(2099, 4, 1), 線, lambda ym: 台, 解く)


def test_未来の住民税年度額と出口の設定は給与の版を変えない():
    d = {"住民税.控除の月": "支給月の月分", "住民税.7月以降": {"2098": "1", "2099": "2"}, "出口.時間の書き方": "60進"}
    a = 根拠._規則の意味(d, "2099-02", date(2099, 1, 1), date(2099, 1, 31), "給与")
    d["住民税.7月以降"]["2099"] = "3"
    d["出口.時間の書き方"] = "10進"
    assert a == 根拠._規則の意味(d, "2099-02", date(2099, 1, 1), date(2099, 1, 31), "給与")
    d["住民税.7月以降"]["2098"] = "3"
    assert a != 根拠._規則の意味(d, "2099-02", date(2099, 1, 1), date(2099, 1, 31), "給与")


def test_有給は給与対象の外の在籍者も含み当日までの本人の元だけを参照する(monkeypatch):
    import 月次
    人 = [{"NO": no, "人.区分": "社員", "氏名": "作り物の人", "入社日": "2098-07-01",
          "有給の始めの日": "2099-01-01", "有給の始めの残り": "10", "有給の始めの繰越": "0"}
         for no in ("払う人", "給与対象外の在籍者", "退職した人")]
    人[2]["退職日"] = "2098-12-31"
    人.append({"NO": "委託の人", "人.区分": "委託"})
    inp = {"基準の日": "2099-01-31", "会社の値": {}, "人": 人}
    monkeypatch.setattr(月次.繋, "有給の入力", lambda *a, **k: {"入力": deepcopy(inp), "仮の値": []})
    monkeypatch.setattr(月次.有給, "法の表", lambda *a: {"勤続の月": [6, 18, 30], "通常": [10, 11, 12], "時効の年": 2})
    monkeypatch.setattr(月次.有給, "管理表", lambda *a, **k: pytest.fail("有給の数を計算した"))
    rows = [{"会社": "作り物", "NO": no, "支給月": "2099-02", "日付": f"2099-01-{d:02d}", "日の種類": "勤務"}
            for no in ("払う人", "給与対象外の在籍者") for d in range(1, 32)]
    前 = [{"会社": "作り物", "NO": "払う人", "支給月": "2098-12", "日付": "2098-11-01", "日の種類": "勤務"}]
    年 = lambda ym: {"確定した勤怠": rows if ym[:4] == "2099" else 前}
    ids, 元, unknown = 根拠._有給の成果物の元("作り物", "2099-02", {}, {}, 年)
    assert ids == ["払う人", "給与対象外の在籍者"] and not unknown
    before = {n: 根拠.指紋(v) for n, v in 元.items()}
    前[0]["日の種類"] = "欠勤"
    rows.append({"会社": "作り物", "NO": "払う人", "支給月": "2099-03", "日付": "2099-02-01", "日の種類": "休暇", "休暇の種類": "年休"})
    assert before == {n: 根拠.指紋(v) for n, v in 根拠._有給の成果物の元("作り物", "2099-02", {}, {}, 年)[1].items()}
    rows[4].update({"日の種類": "休暇", "休暇の種類": "年休", "休暇の単位": "全日"})
    after = {n: 根拠.指紋(v) for n, v in 根拠._有給の成果物の元("作り物", "2099-02", {}, {}, 年)[1].items()}
    assert before["払う人"] != after["払う人"]
    assert before["給与対象外の在籍者"] == after["給与対象外の在籍者"]
    rows.pop(10)
    ids, 元, unknown = 根拠._有給の成果物の元("作り物", "2099-02", {}, {}, 年)
    assert ids == ["払う人", "給与対象外の在籍者"]
    assert set(元) == {"給与対象外の在籍者"} and set(unknown) == {"払う人"}


def test_有給の付与の表は段の順序が変われば指紋も変わる():
    a = 根拠.指紋(根拠._順序を残す({"会社の付与日数": [10, 11, 12]}))
    b = 根拠.指紋(根拠._順序を残す({"会社の付与日数": [12, 11, 10]}))
    assert a != b


def test_現在の人の休日と勤務の型はその人の勤怠の版に入る(入力の小さな口):
    場 = 入力の小さな口
    場[3]["決まり"][("作り物", "人甲")]["勤務の型"] = {"作り物の型": {"時間.日の所定": "8"}}
    場[4]["確定した勤怠"][0]["勤務の型"] = "作り物の型"
    a = _入力(場)
    場[5]["人の休日"]["人甲"] = {"2099-01-10": True, "2099-03-10": True}
    b = _入力(場)
    assert a["勤怠の版"]["人甲"] != b["勤怠の版"]["人甲"]
    assert a["勤怠の版"]["人乙"] == b["勤怠の版"]["人乙"]
    場[3]["決まり"][("作り物", "人甲")]["勤務の型"]["作り物の型"]["時間.日の所定"] = "7"
    c = _入力(場)
    assert b["勤怠の版"]["人甲"] != c["勤怠の版"]["人甲"]
    assert b["勤怠の版"]["人乙"] == c["勤怠の版"]["人乙"]


@pytest.fixture
def 段の正本の口(monkeypatch):
    """IOと法の表だけ作り物にし、段の解決・期間・休日の文脈は実際の入口を通す。"""
    import json
    from types import SimpleNamespace
    import 月次
    from drive口 import 置き場
    from 出口 import 出す, 形
    from 芯.計算 import 暦, 引く口
    from 芯.集計 import 法の線の橋
    calendar = {"休みの曜日": [], "祝日": "休み", "会社の休み": []}
    def rule(k, v, 段="会社", 対象=""):
        return {"会社": "作り物", "段": 段, "対象": 対象, "項目": k, "値": v,
                "適用開始": "2098-01", "出所": "作り物の確認"}
    masters = {
        "会社": [{"会社": "作り物", "項目": k, "今の値": v, "適用開始": "2098-01"}
                 for k, v in {"支払.締め日": "末", "支払.支給日": "25"}.items()],
        "締めのルール": [rule("時間.暦", json.dumps(calendar, ensure_ascii=False)), rule("時間.週の起算", "日"),
                     *(rule("時間.日の所定", h, "勤務の型", t) for t, h in (("型甲", "8"), ("型乙", "7")))],
        "計算のルール": [rule("支払.支給の月", "翌月"), rule("支払.支給日が休日", "前倒し")],
        "勤務の型": [{"会社": "作り物", "型の名": t} for t in ("型甲", "型乙")],
        "社員": [{"会社": "作り物", "NO": n, "勤務の型": t, "人.区分": "社員", "氏名": "作り物の人"}
                 for n, t in (("人甲", "型甲"), ("人乙", "型乙"))]}
    rows = {"確定した勤怠": [{"会社": "作り物", "支給月": "2099-02", "NO": n,
             "日付": "2099-01-01", "日の種類": "勤務", "勤務の型": t}
             for n, t in (("人甲", "型甲"), ("人乙", "型乙"))], "確定した勤怠の区間": [],
            "読んだままの勤怠": [], "読んだままの勤怠の区間": [], "月の数字の口": [], "締まった勤怠": [], "その月だけの指示": []}
    holidays = set()
    def grids():
        out = {}
        for k, xs in rows.items():
            h = list(dict.fromkeys(["会社", "支給月", "NO", *(c for x in xs for c in x)]))
            out[k] = [h, *[[x.get(c, "") for c in h] for x in xs]]
        return out
    class 口:
        def タブを並べる(self, _id):
            return list(rows)
        def 字を読む(self, _id):
            return "作り物の出力の決まり"
    monkeypatch.setattr(根拠.型の口, "マスタのタブたち", lambda: list(masters))
    monkeypatch.setattr(置き場, "マスタを読む", lambda _口, _p, t: deepcopy(masters[t]))
    monkeypatch.setattr(出す, "_台帳を読む", lambda _口, _id, 要る, *_: {k: v for k, v in grids().items() if k in 要る})
    monkeypatch.setattr(暦, "祝日", lambda y, *a, **k: ({d for d in holidays if d.year == y}, "作り物の祝日表"))
    monkeypatch.setattr(引く口, "引く", lambda 名, *_a, **_k: SimpleNamespace(値={"作り物の表": 名}, 出所="作り物"))
    monkeypatch.setattr(法の線の橋, "法の線を引く", lambda *a, **k: {"値": {"作り物の線": "1"}})
    monkeypatch.setattr(形, "形をmdから読む", lambda *a: {"名": "作り物", "鍵の欄": "番号", "氏名の欄": "名前", "文字コード": "utf-8", "委託も取り込む": False})
    monkeypatch.setattr(根拠, "_有給の成果物の元", lambda *a: ([], {}, {}))
    for name in ("集計する", "計算する", "賞与を計算する", "月を回す"):
        monkeypatch.setattr(月次, name, lambda *a, **k: pytest.fail("指紋の収集から実計算を呼んだ"))
    p = {"会社": "作り物", "顧客ID": "901", "台帳": "作り物の台帳", "事務所のルール": "作り物の決まり"}
    def read(*, 未確認を許す=False):
        out = 根拠.入力を読む(口(), p, "209902", "月")
        if not 未確認を許す:
            assert not out["読めない"] and not out["人の読めない"] and not out["勤怠の読めない"], out
        return out
    def change(項目, 値, 段="会社", 対象=""):
        for t in ("締めのルール", "計算のルール"):
            for r in masters.get(t, []):
                if r.get("項目") == 項目 and r.get("段") == 段 and str(r.get("対象") or "") == 対象:
                    r["値"] = 値
                    return
        job = next(x["仕事"] for x in 根拠.型の口.項目たち() if x["項目"] == 項目)
        tab = next(k for k, v in 月次.段.ルールのタブ.items() if v == job)
        masters.setdefault(tab, []).append({"会社": "作り物", "段": 段, "対象": 対象,
                   "項目": 項目, "値": 値, "適用開始": "2098-01", "出所": "作り物の確認"})
    return read, change, rows, calendar, holidays, masters


@pytest.mark.parametrize("元", ["確定した勤怠", "月の数字の口"])
@pytest.mark.parametrize("指定,賃金,固定", [
    ("使わない", "月給", True), ("使う", "月給", False),
    ("不明", "月給", False), ("使わない", "時給", False),
])
def test_固定月給の管理年休だけでは給与の参照に平均賃金の過去を要求しない(段の正本の口, 元, 指定, 賃金, 固定):
    read, change, rows, *_ = 段の正本の口
    change("支払.固定月給の勤怠", 指定, "人", "人甲")
    change("支払.賃金の形", 賃金, "人", "人甲")
    change("有給.1日の賃金", "平均賃金")
    for row in rows["確定した勤怠"]:
        row.update({"休暇の種類": "", "休暇の単位": ""})
    before = read()
    if 元 == "確定した勤怠":
        rows[元][0].update({"日の種類": "休暇", "休暇の種類": "年休", "休暇の単位": "全日"})
    else:
        rows[元].append({"会社": "作り物", "NO": "人甲", "支給月": "2099-02", "項目": "年休（全日）", "値": "1"})
    原文 = deepcopy(rows)
    after = read(未確認を許す=True)
    assert not after["読めない"] and not after["勤怠の読めない"]
    assert after["人の版"]["人乙"] == before["人の版"]["人乙"]
    assert rows == 原文  # 管理用の記録を給与の依存から外しても消さない。
    if 固定:
        assert after["勤怠対象の鍵"] == ["人乙"]
        assert not after["人の読めない"] and after["人の版"] == before["人の版"]
    else:
        assert "人甲" in after["勤怠対象の鍵"] and "人甲" not in after["人の版"]
        assert "平均賃金の元" in str(after["人の読めない"]["人甲"])


def test_段解決の全勤務型を本人の指紋へ混ぜず当月に使った日別型は残す(段の正本の口):
    read, change, rows, *_ = 段の正本の口
    a = read()
    change("時間.日の所定", "6", "勤務の型", "型乙")
    b = read()
    assert a["人の版"]["人甲"] == b["人の版"]["人甲"]
    assert a["勤怠の版"]["人甲"] == b["勤怠の版"]["人甲"]
    assert a["人の版"]["人乙"] != b["人の版"]["人乙"]
    # 既定は型甲でも、実際に型乙の日を持つ月は型乙の変更が効く。
    rows["確定した勤怠"][0]["勤務の型"] = "型乙"
    c = read()
    change("時間.日の所定", "5", "勤務の型", "型乙")
    d = read()
    assert c["人の版"]["人甲"] != d["人の版"]["人甲"]
    assert c["勤怠の版"]["人甲"] != d["勤怠の版"]["人甲"]


@pytest.mark.parametrize("日, 効く", [("2098-12-31", True), ("2098-12-01", False)])
def test_前月の日別型も当月へ届く週境界だけ指紋へ入れる(段の正本の口, 日, 効く):
    read, change, rows, *_ = 段の正本の口
    rows["確定した勤怠"].append({"会社": "作り物", "支給月": "2099-01", "NO": "人甲",
                              "日付": 日, "日の種類": "勤務", "勤務の型": "型乙"})
    a = read()
    change("時間.日の所定", "6", "勤務の型", "型乙")
    b = read()
    assert (a["人の版"]["人甲"] != b["人の版"]["人甲"]) is 効く
    assert (a["勤怠の版"]["人甲"] != b["勤怠の版"]["人甲"]) is 効く


def test_会社の暦の複製も当月へ絞り未来の休日だけでは給与を失効させない(段の正本の口):
    import json
    read, change, _, calendar, *_ = 段の正本の口
    a = read()
    calendar["会社の休み"].append("2099-12-31")
    change("時間.暦", json.dumps(calendar, ensure_ascii=False))
    b = read()
    assert a["人の版"] == b["人の版"] and a["勤怠の版"] == b["勤怠の版"]
    calendar["会社の休み"].append("2099-01-10")
    change("時間.暦", json.dumps(calendar, ensure_ascii=False))
    c = read()
    assert all(b["人の版"][n] != c["人の版"][n] for n in ("人甲", "人乙"))


@pytest.mark.parametrize("元", ["会社の休み", "祝日の表"])
def test_年平均の有効暦は当年末まで参照し翌年は参照しない(段の正本の口, 元):
    import json
    read, change, _, calendar, holidays, _ = 段の正本の口
    change("時間.月の所定日数の出し方", "年平均")
    change("時間.月の所定時間の出し方", "年平均")
    a = read()
    def add(day):
        if 元 == "会社の休み":
            calendar["会社の休み"].append(day)
            change("時間.暦", json.dumps(calendar, ensure_ascii=False))
        else:
            holidays.add(date.fromisoformat(day))
    add("2100-01-10")
    b = read()
    assert a["人の版"] == b["人の版"]
    add("2099-12-31")
    c = read()
    assert all(b["人の版"][n] != c["人の版"][n] for n in ("人甲", "人乙"))
    assert b["勤怠の版"] == c["勤怠の版"]


def test_フレックスの過去月も段で解いた全型から実際の参照日で使う型だけ選ぶ():
    from 初期設定 import 段の解決 as 段
    close = [{"会社": "作り物", "段": "勤務の型", "対象": t, "項目": "時間.日の所定", "値": v,
              "適用開始": "2098-01", "出所": "作り物の確認"} for t, v in (("型甲", "8"), ("型乙", "7"))]
    def resolve(ym):
        r = 段.解く(ym, 社員=[{"会社": "作り物", "NO": "人甲", "勤務の型": "型甲", "人.区分": "社員"}],
                  勤務の型=[{"会社": "作り物", "型の名": t} for t in ("型甲", "型乙")], 締めのルール=close)
        d = r["決まり"][("作り物", "人甲")]
        d.update({"時間.制度": "フレックス", "時間.週の起算": "日",
                  "時間.フレックスの清算期間": {"起算日": "2099-02-01", "終わりの日": "2099-04-30"}})
        return r["決まり"], {}, r, date.fromisoformat(ym + "-01"), date.fromisoformat(ym + "-28")
    rules = resolve("2099-04")[0][("作り物", "人甲")]
    ledger = {"確定した勤怠": [{"会社": "作り物", "NO": "人甲", "支給月": f"2099-0{m}",
                  "日付": f"2099-0{m}-01", "日の種類": "勤務", "勤務の型": "型甲"} for m in (2, 3)],
              "締まった勤怠": [{"NO": "人甲", "支給月": f"2099-0{m}", "締めの状態": "締めた"} for m in (2, 3)]}
    def read():
        return 根拠._フレックスの元("作り物", "人甲", "2099-04", rules, date(2099, 4, 1),
                  {"見張り": {"時間.フレックスの清算の月の上限": 3}}, lambda _: ledger, resolve)
    a = read()
    close[1]["値"] = "6"
    assert a == read()
    ledger["確定した勤怠"][0]["勤務の型"] = "型乙"
    b = read()
    close[1]["値"] = "5"
    assert b != read()


@pytest.mark.parametrize("固定値, 年を読む", [("", False), ("0", False), ("0:00", False), ("160:00", True)])
def test_固定所定の年平均照合は正本の時間の値が正の時だけ年の暦を保持する(段の正本の口, 固定値, 年を読む):
    import json
    read, change, _, calendar, *_ = 段の正本の口
    change("時間.月の所定時間の出し方", "固定の値")
    change("時間.月の所定時間", 固定値)
    a = read()
    calendar["会社の休み"].append("2099-12-31")
    change("時間.暦", json.dumps(calendar, ensure_ascii=False))
    b = read()
    assert (a["人の版"] != b["人の版"]) is 年を読む
    assert a["勤怠の版"] == b["勤怠の版"]


def test_年平均の日割は入退社で実際に期間が欠ける月だけ当年の暦を保持する():
    d = {"人.区分": "社員", "日割.入退社": "所定日割", "日割.割る数": "年平均の所定日数",
         "人.入社日": "2098-01-01", "時間.暦": {"会社の休み": ["2099-12-31", "2100-01-01"]}}
    def cal():
        return 根拠._規則の意味(d, "2099-02", date(2099, 1, 1), date(2099, 1, 31), "給与")["時間.暦"]
    assert cal()["会社の休み"] == {"並びの位置": {}}
    d["人.入社日"] = "2099-01-10"
    assert cal()["会社の休み"] == {"並びの位置": {"0": "2099-12-31"}}
    d["日割.入退社"] = "時間割り"
    assert cal()["会社の休み"] == {"並びの位置": {}}
