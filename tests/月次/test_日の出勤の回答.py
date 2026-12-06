"""採用した日別の扱いを、原本→確定勤怠→日の数えへ通す（作り物だけ）。"""
from copy import deepcopy
from dataclasses import replace
from datetime import date

import pytest
import AIの読み  # noqa: E402

import drive口
import 月次
from 初期設定 import 質問と回答 as qa
from 初期設定 import 入口の文脈 as 文脈
from 初期設定 import 日の場面, 設問
from 月次 import 答えの書き戻し as 書
from 芯.集計.日 import 日を数える
from 芯.集計.形 import 決まり, 法の線
from tests.初期設定 import test_初期設定_給与の関所 as 作
from tests.計算 import 作る_計算
from tests.集計 import 作る_集計
from 出口 import 版の口  # noqa: E402

社, 月, 人, 日 = 作.C, "2027-02", "0001", "2027-02-03"
項目, 場面 = "時間.時給者の遅れた出勤", "遅れた出勤の日"


def _範囲(*, target=人, day=日, month=月):
    return {"段": "人", "対象": target, "項目": 項目, "場面": 場面,
            "適用": {"単位": "日付", "開始": day, "終了": day}, "効く月": month}


def _回答(value="打刻どおり", *, scope=None, done=False, source="https://answer.example.invalid/day"):
    scope = _範囲() if scope is None else scope
    q = qa.問い("Q-作-出勤", 社, 月, "2027-02-25", "この日の出勤の数え方", "", "答えた", 仕事="締め",
                 確認範囲=qa.確認範囲の字([scope]) if scope else "")
    f = qa.振り分け(q.鍵, 社, 人, "確定した勤怠の日", 項目, value, 月, done,
                     原本リンク=source, 適用する確認範囲=q.確認範囲)
    # 元の回答文を書き換えず、採用済みの振り分け値を読む（文の再判定で扱いを推さない）。
    a = qa.答え(q.鍵, "作り物の対象日について回答しました", "2027-02-25", source)
    return qa.表([q], [a], [f])


def _準備(tmp_path, *, 承知=True):
    tab = 作._タブ(会社={項目: "始業から"},
                  型={"日勤": {"時間.休憩の表": "退勤13:00超50分", "時間.打刻の丸めの単位": "1",
                                "法の線.承知": "時間.休憩の表=Q-作-休憩" if 承知 else ""}},
                  人={人: {"支払.賃金の形": "時給"}})
    original = [AIの読み.原本("Excel出勤簿", {
        "原本の名前": "作り物の出勤.xlsx", "見出し": ["氏名", "日付", "出勤", "退勤", "区分"],
        "行": [[作.人たち[p], d, "12:11", "18:07", ""] for p, d in
               [(人, 日), (人, "2027-02-04"), ("0002", 日)]]})]
    common = {"顧客ID": 社, "確定した勤怠": 月次.台帳の形.表にする("確定した勤怠", []),
              "置き場": 作る_計算.置き場(tmp_path)}
    return tab, original, common


def _手順を読む(grids, steps):
    """正式口の返した手順を作り物の格子へ当て、同じ読む口で戻す（外部へ書かない）。"""
    for step in steps:
        if step.get("タブ") not in grids:
            continue
        grid = grids[step["タブ"]]
        if step["する"] == "行を足す":
            grid.extend([[row.get(k, "") for k in grid[0]] for row in step["値"]])
        elif step["する"] == "値を書く":
            row, col = drive口.セルの番地(step["範囲"].split(":")[0])
            for i, values in enumerate(step["値"]):
                grid[row - 1 + i][col - 1:col - 1 + len(values)] = values
    return qa.読む(grids)


@pytest.mark.parametrize("value,mark,work,late", [
    ("打刻どおり", "打刻どおりと確認", 306, 191),
    ("始業から", "始業から扱い", 497, 0),
])
def test_採用した扱いが確定勤怠と読戻しを通りその日だけの数えへ届く(tmp_path, value, mark, work, late):
    tab, original, common = _準備(tmp_path)
    book = _回答(value)
    result = 月次.答えを確定した勤怠へ(月, 社, tab, original, book, **common)
    assert not result["止まった答え"] and not result["保留する日"], result
    A, B = 月次.台帳の形.確定した勤怠を読む(result["確定した勤怠"], result["確定した勤怠の区間"])
    assert [(a["NO"], a["日付"], a["印"]) for a in A] == [(人, 日, mark)]
    assert [(b["始め"], b["終わり"] ) for b in B] == [("12:11", "18:07")]
    assert all(a["直した訳"] == "問い:Q-作-出勤" for a in 月次.台帳の形.行たち(result["確定した勤怠"]))
    actual = {"会社": {社: {"台帳": {k: result[k] for k in ("確定した勤怠", "確定した勤怠の区間")}}},
              "期待する勤怠": result["期待する勤怠"]}
    assert 書.期待した勤怠と合う(book.振り分けたち[0], actual, 月)
    changed = deepcopy(actual)
    row = changed["会社"][社]["台帳"]["確定した勤怠"]
    row[1][row[0].index("印")] = ""
    assert not 書.期待した勤怠と合う(book.振り分けたち[0], changed, 月)
    resolved = 月次.段.解く(月, **tab)
    day = 日を数える({**A[0], "日付": date.fromisoformat(日)}, B, 決まり(resolved["決まり"][(社, 人)]),
                  法の線.読む(作る_集計.法の線), lambda d: (None, None))
    assert not day.足りないたち, day.足りないたち
    assert (day.総, day.休憩, day.遅れた出勤) == (work, 50, late)
    raw = 月次.読んだままの勤怠を作る(月, 社, tab, original, **{k: v for k, v in common.items() if k != "顧客ID"})
    assert all(mark not in a["印"] for a in raw["表A"])


@pytest.mark.parametrize("value", ["", "たぶん打刻どおり", "実働っぽく", "打刻どおり／始業から"])
def test_未知や決まり切らない扱いを確認済みにしない(tmp_path, value):
    tab, original, common = _準備(tmp_path)
    result = 月次.答えを確定した勤怠へ(月, 社, tab, original, _回答(value), **common)
    assert not result["確定した勤怠"][1:]
    assert result["止まった答え"] or result["保留する日"]


@pytest.mark.parametrize("missing", ["scope", "source", "month", "person", "wide_date"])
def test_人日支給月原本が揃わない日別の扱いを広げない(tmp_path, missing):
    tab, original, common = _準備(tmp_path)
    s = _範囲()
    if missing == "month":
        s.pop("効く月")
    elif missing == "person":
        s.update(段="会社", 対象="会社")
    elif missing == "wide_date":
        s["適用"]["終了"] = "2027-02-04"
    book = _回答(scope={} if missing == "scope" else s, source="" if missing == "source" else "https://answer.example.invalid/day")
    if missing == "month":
        book = replace(book, 振り分けたち=[replace(book.振り分けたち[0], 効く月="")])
    result = 月次.答えを確定した勤怠へ(月, 社, tab, original, book, **common)
    assert not result["確定した勤怠"][1:]


def test_日付が同じでも翌支給月の承認として再利用しない():
    book = _回答(done=True)
    rows = 文脈.日の問いの行たち(book, 社, 社, 支給月="2027-03")
    answers, _, _ = 文脈.日の答えと止まった答え(社, "2027-03", rows, "2027-02-01", "2027-02-28", [人])
    assert not answers


def test_打刻どおりの回答から未確定の休憩を推測しない(tmp_path):
    tab, original, common = _準備(tmp_path, 承知=False)
    result = 月次.答えを確定した勤怠へ(月, 社, tab, original, _回答(), **common)
    A, B = 月次.台帳の形.確定した勤怠を読む(result["確定した勤怠"], result["確定した勤怠の区間"])
    resolved = 月次.段.解く(月, **tab)
    day = 日を数える({**A[0], "日付": date.fromisoformat(日)}, B, 決まり(resolved["決まり"][(社, 人)]),
                  法の線.読む(作る_集計.法の線), lambda d: (None, None))
    assert any("時間.休憩の表" in str(x) for x in day.足りないたち)


def _方針(*, scopes=None):
    scopes = scopes or [{"段": "人", "対象": 人, "項目": 項目, "場面": 場面, "適用": {"単位": "継続"}}]
    scope = scopes[0]
    q = qa.問い("Q-作-方針", 社, 月, "2027-02-01", "遅れて出勤した日は発生時に確認する", "", "答えた",
                 仕事="締め", 確認範囲=qa.確認範囲の字(scopes))
    a = qa.答え(q.鍵, qa.起きた時に確かめる, "2027-02-01", "https://answer.example.invalid/policy")
    dest = f"マスタ/勤務の型/{scope['対象']}/{scope['項目']}" if scope["段"] == "勤務の型" else "反映しない"
    target = scope["対象"] if scope["段"] == "人" else "会社"
    f = qa.振り分け(q.鍵, 社, target, dest, scope["項目"], qa.起きた時に確かめる, "", True,
                     原本リンク=a.原本リンク, 適用する確認範囲=q.確認範囲)
    return qa.表([q], [a], [f])


def _観測(start="12:11", day=日, who=人):
    a = {"会社": 社, "支給月": 月, "NO": who, "日付": day, "日の種類": "勤務", "読み取りの確かめ": "確認済"}
    b = {**a, "区間の種別": "労働", "区間の番号": "1", "始め": start, "終わり": "18:07", "時刻の出所": "打刻"}
    return a, b


def test_回答済みの翌日だけを新たな日別質問にして回答口へ戻せる(tmp_path):
    policy, daily = _方針(), _回答(done=True)
    book = qa.表(policy.問いたち + daily.問いたち, policy.答えたち + daily.答えたち, policy.振り分けたち + daily.振り分けたち)
    observed = [_観測(), _観測(day="2027-02-04"), _観測(who="0002")]
    A, B = [x[0] for x in observed], [x[1] for x in observed]
    values = {(社, n): {"時間.所定の始業": "9:00", "支払.賃金の形": "時給"} for n in (人, "0002")}
    stop = 月次.止まりを集める(book, 社, 月, 人たち=[人, "0002"], 解いた={"決まり": values}, 会社名=社, 表A=A, 表B=B, 仕事="締め")
    assert [(x["対象"], x["確認範囲"][0]["適用"]["開始"]) for x in stop["止まり"]] == [(人, "2027-02-04")]
    seeds = 設問.種を集める({"会社": 社, "支給月": 月, **stop})
    questions = 設問.まとめる(seeds, 会社=社, 支給月=月, 今日="2027-02-25", 既にある=book, 顧客ID=社,
                           日の判定=日の場面.日の判定(A, B, 社, 決まり=values))
    assert len(questions["問い"]) == 1, questions
    row = questions["問い"][0]
    scope = qa.確認範囲を読む(row["確認範囲"])
    assert [(s["対象"], s["適用"]["開始"], s["効く月"]) for s in scope] == [(人, "2027-02-04", 月)]
    choices = {o["見出し"]: o.get("振り分け") for o in row["選択肢"]}
    assert choices["打刻どおり"][0]["値"] == "打刻どおり"
    assert choices["打刻どおり"][0]["反映先"] == "台帳/確定した勤怠"
    assert choices["始業から"][0]["値"] == "始業から"
    candidates = {k: [qa.振り分け("", 社, **x) for x in v] for k, v in choices.items() if v}
    q, steps = qa.問いを足す(book, 社, 月, "2027-02-25", row["質問"], "確認/作り物.html", candidates, 問いの行=row)
    grids = {qa.Driveのタブ(k): [qa.見出し(k)] for k in ("問い", "答え", "振り分け")}
    received = _手順を読む(grids, steps)
    received = _手順を読む(grids, qa.答えを原本へ入れる(received.問いたち[0], "打刻どおり", "打刻どおり", "2027-02-25",
                                                    "作り物-日別", 今の表=received, 効く月=月))
    assert received.問いたち[0].状態 == qa.答えた
    assert [(f.値, f.効く月) for f in received.振り分けたち] == [("打刻どおり", 月)]
    tab, original, common = _準備(tmp_path)
    result = 月次.答えを確定した勤怠へ(月, 社, tab, original, received, **common)
    A, _ = 月次.台帳の形.確定した勤怠を読む(result["確定した勤怠"], result["確定した勤怠の区間"])
    assert [(a["NO"], a["日付"], a["印"]) for a in A] == [(人, "2027-02-04", "打刻どおりと確認")]
    assert 月次.台帳の形.行たち(result["確定した勤怠"])[0]["直した訳"] == f"問い:{q.鍵}"


@pytest.mark.parametrize("start,wanted", [("08:59", False), ("09:00", False), ("09:01", True), ("", None)])
def test_新しい遅出だけを観測し不明を未発生にしない(start, wanted):
    a, b = _観測(start)
    values = {(社, 人): {"時間.所定の始業": "9:00", "支払.賃金の形": "時給"}}
    out = 日の場面.日の判定([a], [b], 社, 決まり=values)
    assert [x["当たる"] for x in out if x["場面"] == 場面] == [wanted]
    stop = 月次.止まりを集める(_方針(), 社, 月, 人たち=[人], 解いた={"決まり": values}, 会社名=社, 表A=[a], 表B=[b])
    assert bool(stop["止まり"]) is (wanted is not False)
    assert bool(設問.種を集める({"会社": 社, "支給月": 月, **stop})) is (wanted is True)


@pytest.mark.parametrize("change", ["none", "person", "date", "month", "question", "source", "mark", "no_month"])
def test_確定勤怠の承認は同じ人日支給月と原本と問いだけを認める(tmp_path, change):
    tab, original, common = _準備(tmp_path)
    result = 月次.答えを確定した勤怠へ(月, 社, tab, original, _回答(), **common)
    raw = 月次.読んだままの勤怠を作る(月, 社, tab, original, **{k: v for k, v in common.items() if k != "顧客ID"})
    proof = 月次._直した訳の照らしの元(_回答(done=True), 社, 支給月=月)
    p = proof["問いの確認範囲"][0]
    if change == "person":
        p["確認範囲"][0]["対象"] = "0002"
    elif change == "date":
        p["確認範囲"][0]["適用"].update(開始="2027-02-04", 終了="2027-02-04")
    elif change in ("month", "no_month"):
        p["支給月"] = "2027-03" if change == "month" else ""
    elif change == "question":
        p["問いの鍵"] = "Q-作-別"
    elif change == "source":
        p["原本リンク"] = ""
    elif change == "mark":
        result["確定した勤怠"][1][result["確定した勤怠"][0].index("印")] = ""
    checked = 月次.勤怠の照らし.照らす(raw["読んだままの勤怠"], raw["読んだままの勤怠の区間"],
                                     result["確定した勤怠"], result["確定した勤怠の区間"], **proof)
    mismatch = [x for x in checked.挙がり if x["種類"] == "日の出勤の扱い"]
    assert bool(mismatch) is (change != "none"), checked.挙がり


@pytest.mark.parametrize("reverse", [False, True])
def test_同じ日の相反する採用候補を受付順で選ばない(tmp_path, reverse):
    tab, original, common = _準備(tmp_path)
    a, b = _回答(), _回答("始業から", source="https://answer.example.invalid/another")
    book = qa.表(a.問いたち, [*a.答えたち, *b.答えたち], [*a.振り分けたち, *b.振り分けたち])
    if reverse:
        book.答えたち.reverse()
        book.振り分けたち.reverse()
    result = 月次.答えを確定した勤怠へ(月, 社, tab, original, book, **common)
    assert not result["確定した勤怠"][1:]
    assert result["止まった答え"] or result["保留する日"]


@pytest.mark.parametrize("confirmed", [False, True])
def test_二つの相反する承認印を台帳に通さない(confirmed):
    a, b = _観測()
    a.update(印="始業から扱い、打刻どおりと確認", 直した訳="問い:Q-作-出勤")
    with pytest.raises(月次.台帳の形.台帳の形の誤り, match="出勤の扱いが二つ"):
        月次.台帳の形.勤怠の表たち(確定=confirmed, 勤怠=[a], 勤怠の区間=[b])


@pytest.mark.parametrize("unknown", ["知らない形", "", None])
def test_会社の発生時確認は時給者だけで月給者へ広げず未知も未発生にしない(unknown):
    book = _方針()
    scope = qa.確認範囲を読む(book.問いたち[0].確認範囲)[0]
    scope.update(段="会社", 対象="会社")
    book.問いたち[0].確認範囲 = qa.確認範囲の字([scope])
    book.振り分けたち[0].対象 = "会社"
    book.振り分けたち[0].適用する確認範囲 = book.問いたち[0].確認範囲
    forms = {人: "月給", "0002": "時給", "0003": unknown}
    observed = [_観測(who=n) for n in forms]
    A, B = [x[0] for x in observed], [x[1] for x in observed]
    values = {(社, n): {"支払.賃金の形": f, "時間.所定の始業": "9:00"} for n, f in forms.items()}
    stop = 月次.止まりを集める(book, 社, 月, 人たち=list(forms), 解いた={"決まり": values}, 会社名=社, 表A=A, 表B=B)
    assert {x["対象"] for x in stop["止まり"]} == {"0002", "0003"}
    seeds = 設問.種を集める({"会社": 社, "支給月": 月, **stop})
    assert [x["人"] for x in seeds] == [["0002"]]


@pytest.mark.parametrize("override,wanted", [("", True), ("12:11", False), ("?", None)])
def test_遅出の発生は勤務型と曜日の所定を使い日の明示値を優先する(override, wanted):
    a, b = _観測()
    a.update(勤務の型="午後", 所定の始業=override)
    values = {(社, 人): {"支払.賃金の形": "時給", "時間.所定の始業": "13:00",
                         "勤務の型": {"午後": {"時間.所定の始業": {"水": "12:00"}}}}}
    out = 日の場面.日の判定([a], [b], 社, 決まり=values)
    assert [x["当たる"] for x in out if x["場面"] == 場面] == [wanted]


def test_未回答でも別の支給月の日別問いをこの月に持ち込まない():
    book = _回答()
    book.問いたち[0].状態 = qa.聞いている
    book.答えたち.clear()
    book.振り分けたち.clear()
    stop = 月次.止まりを集める(book, 社, "2027-03", 人たち=[人])
    assert not stop["止まり"]


@pytest.mark.parametrize("tier", ["人", "会社"])
@pytest.mark.parametrize("ranges", [[("04", "04")], [("03", "05")], [("03", "03"), ("05", "05")]])
def test_発生時確認を有限や非連続の日付範囲と支給月の外へ広げない(tier, ranges):
    scopes = [{**_範囲(day=f"2027-02-{start}"), "段": tier, "対象": 人 if tier == "人" else "会社",
               "適用": {"単位": "日付", "開始": f"2027-02-{start}", "終了": f"2027-02-{end}"}} for start, end in ranges]
    observed = [_観測(start="" if d == "06" else "12:11", day=f"2027-02-{d}") for d in ("02", "03", "04", "05", "06")]
    A, B = [x[0] for x in observed], [x[1] for x in observed]
    values = {(社, 人): {"時間.所定の始業": "9:00", "支払.賃金の形": "時給"}}
    wanted = sorted({f"2027-02-{d:02}" for start, end in ranges for d in range(int(start), int(end) + 1)})
    book = _方針(scopes=scopes)
    stop = 月次.止まりを集める(book, 社, 月, 人たち=[人], 解いた={"決まり": values}, 会社名=社, 表A=A, 表B=B)
    assert sorted(x["確認範囲"][0]["適用"]["開始"] for x in stop["止まり"]) == wanted
    seeds = 設問.種を集める({"会社": 社, "支給月": 月, **stop})
    assert sorted(d for x in seeds for d in x["日付"]) == wanted
    assert all(x["確認範囲"][0]["効く月"] == 月 for x in stop["止まり"])
    later = 月次.止まりを集める(book, 社, "2027-03", 人たち=[人], 解いた={"決まり": values}, 会社名=社, 表A=A, 表B=B)
    assert not later["止まり"]


@pytest.mark.parametrize("tier", ["人", "会社"])
def test_範囲外の日を対象日の未発生の証拠にせず対象日の欠けは未知を残す(tier):
    scope = {**_範囲(), "段": tier, "対象": 人 if tier == "人" else "会社"}
    scope["適用"]["終了"] = "2027-02-04"
    # 対象の 3 日は遅出なし。4 日は行が欠け、5 日の遅出なしでは穴を埋められない。
    observed = [_観測(start="9:00", day=d) for d in (日, "2027-02-05")]
    A, B = [x[0] for x in observed], [x[1] for x in observed]
    values = {(社, 人): {"時間.所定の始業": "9:00", "支払.賃金の形": "時給"}}
    stop = 月次.止まりを集める(_方針(scopes=[scope]), 社, 月, 人たち=[人], 解いた={"決まり": values}, 会社名=社, 表A=A, 表B=B)
    assert [(x["確認範囲"][0]["適用"]["開始"], bool(x.get("発生した場面"))) for x in stop["止まり"]] == [("2027-02-04", False)]
    assert not 設問.種を集める({"会社": 社, "支給月": 月, **stop})
    missing_monthly = 月次.止まりを集める(_方針(scopes=[scope]), 社, 月, 人たち=[人],
        解いた={"決まり": {(社, 人): {"支払.賃金の形": "月給"}}}, 会社名=社, 表A=[], 表B=[])
    assert not missing_monthly["止まり"]


def test_勤務型のまだ採用できない方針も日付範囲と個人値を保持して確認待ちにする():
    item = "時間.休憩の表"
    scope = {**_範囲(), "段": "勤務の型", "対象": "通常", "項目": item, "場面": "休憩を書いていない日"}
    scope["適用"]["終了"] = "2027-02-05"
    observed = [_観測(day=f"2027-02-{d}", who=n) for n in (人, "0002") for d in ("02", "03", "04", "05", "06")]
    A, B = [x[0] for x in observed], [x[1] for x in observed]
    for a in A:
        a["勤務の型"] = "別型" if a["日付"] == "2027-02-04" else "通常"
    resolved = {"決まり": {(社, n): {"勤務の型": {"通常": {}, "別型": {item: "12:00〜12:50"}}} for n in (人, "0002")},
                "人": {(社, "0002"): {item: "12:00〜12:50"}}}
    stop = 月次.止まりを集める(_方針(scopes=[scope]), 社, 月, 人たち=[人, "0002"], 解いた=resolved,
                           会社名=社, 表A=A, 表B=B, 文脈={"人の型": {人: "通常", "0002": "通常"}})
    # 共通の採用口は、設定値に置けない発生時方針を未確定に残す。別の採用判定を作らない。
    assert [(x["対象"], x["確認範囲"][0]["適用"]) for x in stop["止まり"]] == [(人, scope["適用"])], stop
    assert all("結論がまだ確定していない" in x["何が"] for x in stop["止まり"])
    assert not any(x.get("発生した場面") for x in stop["止まり"])


def test_正式な月の締めが採用済み日を数え新しい日だけ問いへ返す(tmp_path):
    tab, _, common = _準備(tmp_path)
    value = 作._出勤簿()
    for row in value["行"]:
        if row[0] == 作.人たち[人] and row[1] in ("2027/2/3", "2027/2/4"):
            row[2:5] = ["12:11", "18:07", ""]
    original = [AIの読み.原本("Excel出勤簿", value)]
    raw = 月次.読んだままの勤怠を作る(月, 社, tab, original, **{k: v for k, v in common.items() if k != "顧客ID"})
    result = 月次.答えを確定した勤怠へ(月, 社, tab, original, _回答(), **common)
    confirmed = 月次.台帳の形.勤怠の表たち(確定=True,
        勤怠=[x for x in raw["表A"] if (x["NO"], x["日付"]) != (人, 日)],
        勤怠の区間=[x for x in raw["表B"] if (x["NO"], x["日付"]) != (人, 日)])
    confirmed = {k: [*v, *result[k][1:]] for k, v in confirmed.items()}
    policy, daily = _方針(), _回答(done=True)
    book = qa.表(policy.問いたち + daily.問いたち, policy.答えたち + daily.答えたち, policy.振り分けたち + daily.振り分けたち)
    closed = 月次.月を締める(月, 社, tab, **confirmed,
        読んだままの勤怠=raw["読んだままの勤怠"], 読んだままの勤怠の区間=raw["読んだままの勤怠の区間"],
        質問と回答=book, 顧客ID=社,
        締めた日="2027-02-28", パックの版=版の口.パックの版(), 置き場=common["置き場"])
    assert not closed.get("赤"), closed
    daily_stops = [x for x in closed["止まり"] if x.get("発生した場面")]
    assert [(x["対象"], x["確認範囲"][0]["適用"]["開始"]) for x in daily_stops] == [(人, "2027-02-04")]
    assert 人 in {x["NO"] for x in closed["止めた人"]}
    assert 人 not in {x["NO"] for x in closed["書く行"]}
    seeds = 設問.種を集める({"会社": 社, "支給月": 月, **closed})
    assert [x["日付"] for x in seeds if x["何が無いか"] == 項目] == [["2027-02-04"]]
    another = _回答(scope=_範囲(day="2027-02-04"), done=True, source="https://answer.example.invalid/next")
    another.問いたち[0].鍵 = another.答えたち[0].鍵 = another.振り分けたち[0].鍵 = "Q-作-翌日"
    book = qa.表(book.問いたち + another.問いたち, book.答えたち + another.答えたち,
                book.振り分けたち + another.振り分けたち)
    result = 月次.答えを確定した勤怠へ(月, 社, tab, original, book, **common)
    answered = {(r["NO"], r["日付"]) for r in 月次.台帳の形.行たち(result["確定した勤怠"])}
    confirmed = 月次.台帳の形.勤怠の表たち(確定=True,
        勤怠=[x for x in raw["表A"] if (x["NO"], x["日付"]) not in answered],
        勤怠の区間=[x for x in raw["表B"] if (x["NO"], x["日付"]) not in answered])
    confirmed = {k: [*v, *result[k][1:]] for k, v in confirmed.items()}
    closed = 月次.月を締める(月, 社, tab, **confirmed,
        読んだままの勤怠=raw["読んだままの勤怠"], 読んだままの勤怠の区間=raw["読んだままの勤怠の区間"],
        質問と回答=book, 顧客ID=社,
        締めた日="2027-02-28", パックの版=版の口.パックの版(), 置き場=common["置き場"])
    assert not closed["止まり"], closed
    written = next((x for x in closed["書く行"] if x["NO"] == 人), None)
    assert written is not None, closed
    assert str(written["総労働"]) == "8292"  # 16 日×480 分＋2 日×306 分。原本の打刻を保って日から数える。


def _回答済み月を作る(tmp_path, book):
    tab, _, common = _準備(tmp_path)
    value = 作._出勤簿()
    for row in value["行"]:
        if row[0] == 作.人たち[人] and row[1] == "2027/2/3":
            row[2:5] = ["12:11", "18:07", ""]
    original = [AIの読み.原本("Excel出勤簿", value)]
    raw = 月次.読んだままの勤怠を作る(月, 社, tab, original, **{k: v for k, v in common.items() if k != "顧客ID"})
    result = 月次.答えを確定した勤怠へ(月, 社, tab, original, book, **common)
    assert not result["止まった答え"] and not result["保留する日"], result
    confirmed = 月次.台帳の形.勤怠の表たち(確定=True,
        勤怠=[x for x in raw["表A"] if (x["NO"], x["日付"]) != (人, 日)],
        勤怠の区間=[x for x in raw["表B"] if (x["NO"], x["日付"]) != (人, 日)])
    confirmed = {k: [*v, *result[k][1:]] for k, v in confirmed.items()}
    return tab, raw, {k: 月次.台帳の形.行たち(v) for k, v in confirmed.items()}, common


def _月を締める(tab, raw, confirmed, common, book):
    return 月次.月を締める(月, 社, tab, **{k: 月次.台帳の形.表にする(k, rows) for k, rows in confirmed.items()},
        読んだままの勤怠=raw["読んだままの勤怠"], 読んだままの勤怠の区間=raw["読んだままの勤怠の区間"],
        質問と回答=book, 顧客ID=社,
        締めた日="2027-02-28", パックの版=版の口.パックの版(), 置き場=common["置き場"])


@pytest.mark.parametrize("value", ["打刻どおり", "始業から"])
@pytest.mark.parametrize("change", ["休憩", "所定", "日の種類", "休暇", "別の印", "区間の時刻", "区間の追加", "区間の削除"])
def test_反映後に別の事実を変えても出勤の回答を万能な根拠にして締めない(tmp_path, value, change):
    book = _回答(value, done=True)
    tab, raw, confirmed, common = _回答済み月を作る(tmp_path, book)
    a = next(x for x in confirmed["確定した勤怠"] if (x["NO"], x["日付"]) == (人, 日))
    b = next(x for x in confirmed["確定した勤怠の区間"] if (x["NO"], x["日付"]) == (人, 日))
    if change == "休憩":
        a["時刻の無い休憩"] = "0"
    elif change == "所定":
        a["所定の始業"] = "12:11"
    elif change == "日の種類":
        a["日の種類"] = "休日勤務"
    elif change == "休暇":
        a.update(休暇の種類="年休", 休暇の単位="午前半休")
    elif change == "別の印":
        a["印"] += "、定時"
    elif change == "区間の時刻":
        b.update(始め="11:11", 直した訳=a["直した訳"])
    elif change == "区間の追加":
        confirmed["確定した勤怠の区間"].append({**b, "区間の番号": "2", "始め": "18:20", "終わり": "18:40", "直した訳": a["直した訳"]})
    elif change == "区間の削除":
        confirmed["確定した勤怠の区間"].remove(b)
    closed = _月を締める(tab, raw, confirmed, common, book)
    assert not closed.get("赤"), closed
    assert 人 in {x["NO"] for x in closed["止めた人"]}, closed
    assert 人 not in {x["NO"] for x in closed["書く行"]}, closed
    assert any(x["NO"] == 人 and "日の出勤の扱い" in str(x["訳"]) for x in closed["止めた人"]), closed


@pytest.mark.parametrize("piece", ["始業を直した", "問い：Q-作-出勤", "読み直し:2027-02-20"])
def test_頭の無い片や頭に似た片を出勤の回答の外の根拠に数えない(tmp_path, piece):
    book = _回答(done=True)
    tab, raw, confirmed, common = _回答済み月を作る(tmp_path, book)
    a = next(x for x in confirmed["確定した勤怠"] if (x["NO"], x["日付"]) == (人, 日))
    a["所定の始業"] = "12:11"
    a["直した訳"] += f"、{piece}"
    if piece.startswith("問い："):  # 頭に似た片は台帳の形で止まる（書く行へ出ない）
        with pytest.raises(月次.台帳の形.台帳の形の誤り, match="頭が"):
            _月を締める(tab, raw, confirmed, common, book)
        return
    closed = _月を締める(tab, raw, confirmed, common, book)
    assert 人 in {x["NO"] for x in closed["止めた人"]}, closed
    assert 人 not in {x["NO"] for x in closed["書く行"]}, closed
    assert any(x["NO"] == 人 and "日の出勤の扱い" in str(x["訳"]) for x in closed["止めた人"]), closed


def test_頭に似た片は直した訳の形の誤り():
    assert 月次.勤怠の照らし.直した訳の形の誤り("問い：Q1、原本 :a!b!A1")
    assert not 月次.勤怠の照らし.直した訳の形の誤り("問い:Q1、読み直し:2026-01-01、決まり:端数、⟦答え⟧")


def test_同じ日の別の採用済み休憩回答がある修正は出勤回答と併用して締められる(tmp_path):
    book = _回答(done=True)
    tab, raw, confirmed, common = _回答済み月を作る(tmp_path, book)
    scope = {**_範囲(), "項目": "時刻の無い休憩"}
    scope.pop("場面")
    q = qa.問い("Q-作-実績休憩", 社, 月, "2027-02-25", "この日の休憩の分", "", qa.答えた, 仕事="締め",
                 確認範囲=qa.確認範囲の字([scope]))
    a = qa.答え(q.鍵, "時刻の無い休憩=20", "2027-02-25", "https://answer.example.invalid/rest")
    f = qa.振り分け(q.鍵, 社, 人, "確定した勤怠の日", scope["項目"], 日, 月, True,
                     原本リンク=a.原本リンク, 適用する確認範囲=q.確認範囲)
    book = qa.表([*book.問いたち, q], [*book.答えたち, a], [*book.振り分けたち, f])
    day = next(x for x in confirmed["確定した勤怠"] if (x["NO"], x["日付"]) == (人, 日))
    # 出勤の回答は休憩を書かない。別の原本と採用済み回答で反映した行を、月締めで再照合する。
    day["時刻の無い休憩"] = "20"
    day["直した訳"] += f"、問い:{q.鍵}"
    assert "問い:Q-作-出勤" in day["直した訳"] and f"問い:{q.鍵}" in day["直した訳"]
    closed = _月を締める(tab, raw, confirmed, common, book)
    assert not closed.get("赤") and not closed["止まり"], closed
    written = next((x for x in closed["書く行"] if x["NO"] == 人), None)
    assert written is not None, closed
    assert str(written["総労働"]) == "8496"  # 17 日×480 分＋(356−20)分。別回答の実績休憩だけを適用。
