"""固定月給の明示設定を原本→正式な締め→計算→出口へ通す。既存の小さい作り物だけ。"""
from copy import deepcopy

import pytest
import AIの読み  # noqa: E402

import test_月次 as 例
from 初期設定 import 質問と回答 as qa


設定名 = "支払.固定月給の勤怠"
本人 = "0002"


def _回す(tmp_path, *, 人=None, 出勤簿=None, 締まった勤怠=None, **kw):
    return 例._回す(tmp_path, 出勤簿=例._出勤簿から抜く("じろう") if 出勤簿 is None else 出勤簿,
                   人={本人: {設定名: "使わない", **(人 or {})}},
                   締まった勤怠=例._締め({}) if 締まった勤怠 is None else 締まった勤怠, **kw)


def test_正式な締めを通った固定月給は勤怠無しで給与を出し実績欄を空にする(tmp_path):
    _, _, o = _回す(tmp_path)
    assert not o["待つ訳"] and not o["除いた人"], (o["待つ訳"], o["除いた人"])
    assert o["勤怠を給与に使わない人"] == [本人]
    for n in ("関所を通った", "取り込み", "支給控除一覧"):
        assert 例._出た人(o)[n] == set(例.人たち)
    assert not [a for a in o["日の要約"] if a["NO"] == 本人]
    ah, *ar = o["台帳"]["平均賃金の元"]
    平均 = dict(zip(ah, next(a for a in ar if a[ah.index("NO")] == 本人)))
    assert "未算出。0ではない" in 平均["元の仮"]
    assert all(平均[n] == "" for n in 例.月次._平均賃金の元の列)
    head, *rows = o["取り込み"].表
    r = next(r for r in rows if r[head.index("NO")] == 本人)
    assert r[head.index("基本給")] != ""
    assert r[head.index("出勤日数")] == ""


@pytest.mark.parametrize("状態", ["まだ", None])
def test_固定月給でも正式に締めていない人は給与を出さない(tmp_path, 状態):
    _, _, o = _回す(tmp_path, 締まった勤怠=例._締め({本人: 状態}))
    assert 本人 not in 例._出た人(o)["関所を通った"]
    assert [a["NO"] for a in o["締まっていない人"]] == [本人]


@pytest.mark.parametrize("答え", ["休職", "退職・対象外", "休業", "分からない", "病欠", False, 0])
@pytest.mark.parametrize("他の勤怠", [False, True])
def test_当月の無給や対象外の明示指示は正式入口でも本人を止める(tmp_path, 答え, 他の勤怠):
    簿 = 例._出勤簿から抜く("じろう")
    if not 他の勤怠:
        簿["行"] = []
    指示 = [["会社", "NO", "支給月", "項目", "値", "確認"],
           [例.C, 本人, 例.支給月, "0日の理由", 答え, "確認済"]]
    _, _, o = _回す(tmp_path, 出勤簿=簿, **{"その月だけの指示": 指示})
    assert 本人 not in 例._出た人(o)["関所を通った"]
    assert any(a["NO"] == 本人 and "0日の理由" in str(a) for a in o["除いた人"])
    assert 例._出た人(o)["関所を通った"] == (set(例.人たち) - {本人} if 他の勤怠 else set())


@pytest.mark.parametrize("答え", ["休職", "退職・対象外", "欠勤"])
@pytest.mark.parametrize("確認", ["", "要確認"])
def test_未確認の支給指示は当人を止めて原文と確認欄を残す(tmp_path, 答え, 確認):
    指示 = [["会社", "NO", "支給月", "項目", "値", "確認"],
           [例.C, 本人, 例.支給月, "0日の理由", 答え, 確認]]
    元 = deepcopy(指示)
    _, _, o = _回す(tmp_path, **{"その月だけの指示": 指示})
    assert 例._出た人(o)["関所を通った"] == set(例.人たち) - {本人}
    assert any(a["NO"] == 本人 and "確認済でない" in str(a) for a in o["除いた人"])
    assert [r["原文"] for r in o["未確認の支給指示"]] == [dict(zip(*指示))]
    assert 指示 == 元


@pytest.mark.parametrize("上書き", [{"支給月": "2027.01支給"}, {"NO": "0001"}, {"値": ""}, {"値": None}])
def test_未確認の支給指示の前月や他人や空を固定本人へ広げない(tmp_path, 上書き):
    r = {"会社": 例.C, "NO": 本人, "支給月": 例.支給月, "項目": "0日の理由", "値": "休職", "確認": "", **上書き}
    _, _, o = _回す(tmp_path, **{"その月だけの指示": [list(r), list(r.values())]})
    assert 本人 in 例._出た人(o)["関所を通った"]
    assert o["未確認の支給指示"] == []


def test_未確認の支給指示の月が読めなければ固定本人を止める(tmp_path):
    指示 = [["会社", "NO", "支給月", "項目", "値", "確認"],
           [例.C, 本人, "月不明", "0日の理由", "休職", "確認済"]]
    _, _, o = _回す(tmp_path, **{"その月だけの指示": 指示})
    assert 例._出た人(o)["関所を通った"] == set(例.人たち) - {本人}
    assert [r["原文"] for r in o["未確認の支給指示"]] == [dict(zip(*指示))]


@pytest.mark.parametrize("値", ["欠勤", False, 0, [], {}])
@pytest.mark.parametrize("逆順", [False, True])
def test_未確認の支給指示は値の型や確認だけが違う行も順番で消さない(tmp_path, 値, 逆順):
    見出し = ["会社", "NO", "支給月", "項目", "値", "確認", "原本の名前"]
    先 = [例.C, 本人, 例.支給月, "0日の理由", "欠勤" if isinstance(値, str) else "", "確認済", "作り物の指示"]
    未確認 = [例.C, 本人, 例.支給月, "0日の理由", 値, "要確認", "作り物の指示"]
    指示 = [見出し, *([未確認, 先] if 逆順 else [先, 未確認])]
    元 = deepcopy(指示)
    _, _, o = _回す(tmp_path, **{"その月だけの指示": 指示})
    assert 例._出た人(o)["関所を通った"] == set(例.人たち) - {本人}
    assert [r["原文"] for r in o["未確認の支給指示"]] == [dict(zip(見出し, 未確認))]
    assert 指示 == 元


def test_固定月給でも締めた0日の理由を消したら締め直すまで出さない(tmp_path):
    指示 = [["会社", "NO", "支給月", "項目", "値", "確認"],
           [例.C, 本人, 例.支給月, "0日の理由", "欠勤", "確認済"]]
    _, _, 閉じた = _回す(tmp_path / "締め", _締める=True, **{"その月だけの指示": 指示})
    締め = 例._締め({}).当てる(閉じた)
    _, _, o = _回す(tmp_path / "理由を削除", 締まった勤怠=締め)
    assert 本人 not in 例._出た人(o)["関所を通った"]
    assert any(a["NO"] == 本人 and "締めた0日の理由" in str(a) for a in o["除いた人"])
    assert 例._出た人(o)["関所を通った"] == set(例.人たち) - {本人}


def test_固定月給の締めの知らせを設問の入口へそのまま渡せる(tmp_path):
    from 初期設定 import 設問
    _, _, o = _回す(tmp_path, _締める=True)
    assert o["知らせ"]["集計"]
    assert isinstance(設問.種を集める(o), list)


@pytest.mark.parametrize("値", ["", "使う", "不明"])
def test_明示した既知の使わない以外は勤怠無しを通さない(tmp_path, 値):
    _, _, o = _回す(tmp_path, 人={設定名: 値})
    assert 本人 not in 例._出た人(o)["関所を通った"]
    assert any(a["NO"] == 本人 for a in o["除いた人"])


def test_選べる値の外の設定は広い段へ倒さずその人だけ止めて問う(tmp_path):
    # 「不明」は選べる値の外＝芯が読めない。広い段（空＝勤怠を使う）へ黙って倒さず、その人だけ止めて選べる値で直すかを問う
    _, _, o = 例._回す(tmp_path, 人={本人: {設定名: "不明"}})
    assert any(設定名 in t and "選べる値の外" in t for t in o["知らせ"]["段の解決"]), o["知らせ"]
    assert any(q["NO"] == 本人 and 設定名 in str(q) for q in o["問い"]["段の解決"]), o["問い"]["段の解決"]
    assert 本人 not in 例._出た人(o)["関所を通った"]


@pytest.mark.parametrize("上書き", [{設定名: v} for v in (False, 0, [], {})]
                         + [{"支払.賃金の形": "時給"}, {"人.区分": "役員"}])
def test_未知の選択や対象外の組は勤怠が揃っても正式に締めない(tmp_path, 上書き):
    _, _, o = 例._回す(tmp_path, 人={本人: {設定名: "使わない", **上書き}}, _締める=True)
    assert not any(a["NO"] == 本人 for a in o["書く行"])
    assert any(a["NO"] == 本人 and 設定名 in str(a) for a in o["止めた人"])


def test_旧出勤簿無しの設定を併記しても固定月給に勤務を生成しない(tmp_path):
    _, _, o = _回す(tmp_path, 人={"時間.出勤簿が無い": "無い"})
    assert 本人 in 例._出た人(o)["関所を通った"]
    assert not [a for a in o["日の要約"] if a["NO"] == 本人]
    assert not any(r.NO == 本人 and r.項目 in ("出勤日数", "総労働", "欠勤") for r in o["関所を通った"].行たち)


def test_管理用原本の打刻抜けを確定にも実績0にもせず給与から外して保持する(tmp_path):
    book = deepcopy(例.作._出勤簿())
    head = book["見出し"]
    for row in book["行"]:
        if row[0] == "じろう":
            row[head.index("退勤")] = ""
    _, _, o = _回す(tmp_path, 出勤簿=book)
    assert 本人 in 例._出た人(o)["関所を通った"], o["除いた人"]
    assert any(a.get("NO") == 本人 for a in o["勤怠の照らし"])
    kept = o["給与に使わない勤怠"]
    assert kept["読んだままの勤怠"] and kept["読んだままの勤怠の区間"]
    assert all(a["読み取りの確かめ"] != "確認済" for a in kept["読んだままの勤怠"])
    assert 本人 not in 例._出た人(o)["有給の出す行"]
    assert any(a["NO"] == 本人 for a in o["有給の止めた人"])


def _範囲(item="退の時刻が読めない", *, target=本人, tier="人", unit="日付"):
    return {"段": tier, "対象": target, "項目": item,
            "適用": {"単位": unit, "開始": "2027-02-01" if unit == "日付" else "2027-02"}}


def _問いと回す(tmp_path, scopes, *, 人=None):
    tabs = 例.作._タブ(人=例._人({本人: {設定名: "使わない", **(人 or {})}}))
    場 = 例.作る_計算.置き場(tmp_path)
    book = 例.作._出勤簿()
    book["行"] = [row for row in book["行"] if row[0] != "じろう" or row[2]]
    原 = [AIの読み.原本("Excel出勤簿", book)]
    読 = 例.月次.読んだままの勤怠を作る(例.支給月, 例.C, tabs, 原, 置き場=場,
                                確定した勤怠=例.月次.台帳の形.表にする("確定した勤怠", []))
    表 = {**例.月次.台帳の形.勤怠の表たち(確定=True, 勤怠=読["表A"], 勤怠の区間=読["表B"]),
         **{k: 読[k] for k in ("読んだままの勤怠", "読んだままの勤怠の区間")}}
    q = qa.問い("Q-作-管理用", 例.C, 例.支給月, "2027-02-01", "作り物の未確認", "", "聞いている",
               仕事="締め", 確認範囲=qa.確認範囲の字(scopes))
    return 例._確定から回す(tabs, 場, 表, 質問と回答=qa.表([q], [], []), 有給の値={})


def test_本人の日別時刻だけの問いは未確認のまま管理用へ分け有給を保留する(tmp_path):
    o = _問いと回す(tmp_path, [_範囲()])
    assert 本人 in 例._出た人(o)["関所を通った"], o["除いた人"]
    assert not o["止まり"] and not o["問い"]["質問と回答"]
    assert o["管理用勤怠の未確認"]["質問と回答"][0]["問いの鍵"] == "Q-作-管理用"
    assert 本人 not in 例._出た人(o)["有給の出す行"]
    assert any(a["NO"] == 本人 and "管理用勤怠" in a["理由"] for a in o["有給の止めた人"])
    assert all(x["NO"] != 本人 for x in o["日の判定"])


@pytest.mark.parametrize("scopes", [
    [_範囲(), _範囲("社保.標準報酬")],
    [_範囲(target="会社", tier="会社")],
    [_範囲("社員.勤務の型")],
    [_範囲("行に結べない字がある")],
    [_範囲(unit="支給月")],
    [],
])
def test_給与にも効くか構造で決まらない問いは従来どおり止める(tmp_path, scopes):
    o = _問いと回す(tmp_path, scopes)
    assert 本人 not in 例._出た人(o)["関所を通った"]
    assert o["止まり"]


def test_別の人の勤怠の問いを固定月給の人の問いとして外さない(tmp_path):
    o = _問いと回す(tmp_path, [_範囲(target="0001")])
    assert 例._出た人(o)["関所を通った"] == {本人, "0003"}
    assert not o["管理用勤怠の未確認"]["質問と回答"]


@pytest.mark.丸めの根拠を見る
def test_丸めの根拠の確認が無くても人は止めない(tmp_path):
    """丸めの根拠は会社ごとの知らせ（2026-12-06〜 人は止めない）。確認済の記録が在っても無くても本人は関所を通る。"""
    record = {"会社": 例.C, "NO": "", "項目": "端数.時間単価", "前の値": "",
              "新しい値": "50銭未満切捨て以上切上げ", "適用支給月": 例.支給月,
              "記録日": "2027-02-01", "確かめ": "確認済"}
    _, _, o = _回す(tmp_path / "単価を確認", 変更の記録=[record])
    assert 本人 in 例._出た人(o)["関所を通った"], o["除いた人"]
    _, _, 未確認 = _回す(tmp_path / "単価が未確認")
    assert 本人 in 例._出た人(未確認)["関所を通った"], 未確認["除いた人"]


def test_勤怠の集計だけに要る空設定の網は固定月給を止めない(tmp_path):
    _, _, o = _回す(tmp_path, 会社={"時間.打刻の丸めの単位": "", "割増.法定内残業の率": ""})
    assert 本人 in 例._出た人(o)["関所を通った"], o["除いた人"]
    assert any(q["項目"] == "時間.打刻の丸めの単位" for q in o["足りない設定"]["欠け"])


def _日別と固定の混在(tmp_path, *, 翌日も回答=False, 翌日の月="2027-02"):
    import test_日の出勤の回答 as 日別

    tab = 日別.作._タブ(会社={日別.項目: "始業から"},
        型={"日勤": {"時間.休憩の表": "退勤13:00超50分", "時間.打刻の丸めの単位": "1"}},
        人={日別.人: {"支払.賃金の形": "時給"}, 本人: {設定名: "使わない"}})
    value = 日別.作._出勤簿()
    for row in value["行"]:
        if row[0] in (日別.作.人たち[日別.人], 日別.作.人たち[本人]) and row[1] in ("2027/2/3", "2027/2/4"):
            row[2:5] = ["12:11", "18:07", ""]
            if row[0] == 日別.作.人たち[本人] and row[1] == "2027/2/4":
                row[3] = ""  # 管理用原本の打刻抜けも、給与の遅出の問いへ転用しない。
    original = [AIの読み.原本("Excel出勤簿", value)]
    common = {"顧客ID": 日別.社, "確定した勤怠": 例.月次.台帳の形.表にする("確定した勤怠", []),
              "置き場": 例.作る_計算.置き場(tmp_path)}
    policy = 日別._方針(scopes=[{"段": "会社", "対象": "会社", "項目": 日別.項目,
                              "場面": 日別.場面, "適用": {"単位": "継続"}}])
    daily = 日別._回答(done=True)
    book = qa.表(policy.問いたち + daily.問いたち, policy.答えたち + daily.答えたち, policy.振り分けたち + daily.振り分けたち)
    if 翌日も回答:
        another = 日別._回答(scope=日別._範囲(day="2027-02-04", month=翌日の月), done=True,
                           source="https://answer.example.invalid/mixed-next")
        another.問いたち[0].鍵 = another.答えたち[0].鍵 = another.振り分けたち[0].鍵 = "Q-作-混在翌日"
        another.振り分けたち[0].効く月 = 翌日の月
        book = qa.表(book.問いたち + another.問いたち, book.答えたち + another.答えたち, book.振り分けたち + another.振り分けたち)
    raw = 例.月次.読んだままの勤怠を作る(日別.月, 日別.社, tab, original, **{k: v for k, v in common.items() if k != "顧客ID"})
    result = 例.月次.答えを確定した勤怠へ(日別.月, 日別.社, tab, original, book, **common)
    answered = {(a["NO"], a["日付"]) for a in 例.月次.台帳の形.行たち(result["確定した勤怠"])}
    A = [a for a in raw["表A"] if (a["NO"], a["日付"]) not in answered and a["読み取りの確かめ"] == "確認済"]
    keys = {(a["NO"], a["日付"]) for a in A}
    tables = 例.月次.台帳の形.勤怠の表たち(確定=True, 勤怠=A,
        勤怠の区間=[b for b in raw["表B"] if (b["NO"], b["日付"]) in keys])
    tables = {k: [*rows, *result[k][1:]] for k, rows in tables.items()}
    confirmed = {k: 例.月次.台帳の形.行たち(rows) for k, rows in tables.items()}
    return 日別, tab, raw, confirmed, common, book


@pytest.mark.parametrize("翌日の月", ["2027-02", "2027-03"])
def test_固定月給の管理記録を保持し時給者の未回答日だけを月締めと問いで止める(tmp_path, 翌日の月):
    日別, tab, raw, confirmed, common, book = _日別と固定の混在(tmp_path, 翌日も回答=True, 翌日の月=翌日の月)
    closed = 日別._月を締める(tab, raw, confirmed, common, book)
    assert not closed.get("赤"), closed
    written = {a["NO"]: a for a in closed["書く行"]}
    assert 本人 in written and closed["勤怠を給与に使わない人"] == [本人], closed
    assert all(written[本人].get(k, "") == "" for k in ("総労働", "出勤日数", "欠勤"))
    assert all(a["NO"] != 本人 for a in closed["日の判定"])
    kept = closed["給与に使わない勤怠"]["読んだままの勤怠"]
    assert any(a["NO"] == 本人 and a["日付"] == "2027-02-04" and a["読み取りの確かめ"] != "確認済" for a in kept)
    seeds = 日別.設問.種を集める({"会社": 日別.社, "支給月": 日別.月, **closed})
    assert all(本人 not in s.get("人", []) for s in seeds)
    if 翌日の月 == 日別.月:
        assert not closed["止まり"] and not seeds
        assert str(written[日別.人]["総労働"]) == "8292"
    else:
        assert 日別.人 not in written
        assert [(s["対象"], s["確認範囲"][0]["適用"]["開始"]) for s in closed["止まり"]] == [(日別.人, "2027-02-04")]
        assert [(s["人"], s["日付"]) for s in seeds if s["何が無いか"] == 日別.項目] == [([日別.人], ["2027-02-04"])]


def test_固定月給が同居しても時給者の出勤回答で別の事実を変更した月は締めない(tmp_path):
    日別, tab, raw, confirmed, common, book = _日別と固定の混在(tmp_path, 翌日も回答=True)
    day = next(a for a in confirmed["確定した勤怠"] if (a["NO"], a["日付"]) == (日別.人, 日別.日))
    day["時刻の無い休憩"] = "0"
    closed = 日別._月を締める(tab, raw, confirmed, common, book)
    assert 本人 in {a["NO"] for a in closed["書く行"]}
    assert 日別.人 not in {a["NO"] for a in closed["書く行"]}
    assert any(a["NO"] == 日別.人 and "日の出勤の扱い" in str(a["訳"]) for a in closed["止めた人"])
