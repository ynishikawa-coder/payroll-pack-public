"""作り物の Drive の上で、道具/移し/質問と回答.py が前の版の 質問と回答（1_問い に 宛先 の列・反映先 お客さん待ち・0_一覧 が無い）を
今の型へ直すこと（乾いた回しは書かない・印が違えば書かない・控えと記録を置く・2 度目は何もしない）。値は全部作り物。"""
import importlib.util
import json
import pytest
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

from drive口.作り物 import 作り物のDrive
from 初期設定 import 型の口
from 初期設定 import 質問と回答 as qa
import 作り物の顧客ID as 顧客  # noqa: E402

根 = Path(__file__).resolve().parents[2]


def _読む(名, path):
    s = importlib.util.spec_from_file_location(名, path)
    m = importlib.util.module_from_spec(s)
    s.loader.exec_module(m)
    return m


移 = _読む("質問と回答の移し", 根 / "道具" / "移し" / "質問と回答.py")

_当s = importlib.util.spec_from_file_location("移しを当てる_質問と回答の部品", 根 / "道具" / "移しを当てる.py")
_当 = importlib.util.module_from_spec(_当s)
_当s.loader.exec_module(_当)
def _部品(argv, *, 口, 今=None):
    """部品は 道具/移しを当てる.py --部品 質問と回答 でだけ回る（形を書く命令は 1 つ）。"""
    return _当.main(["--部品", "質問と回答", *argv], 口=口, 今=今)
組 = _読む("移しの点検の試験_借り_質問と回答", Path(__file__).resolve().parents[1] / "移し" / "test_作り物_移しの点検.py")
組.書けない作り物 = 作り物のDrive
今 = datetime(2099, 3, 10, 9, 30, 0, tzinfo=ZoneInfo("Asia/Tokyo"))
前の待ち = "聞き直し（お客さん待ち）"


def _問い(鍵, 状態=qa.まだ聞いていない, リンク=""):
    return dict(問いの鍵=鍵, 顧客ID=顧客.自社, 聞いた支給月="2099-02", 聞いた日="2099-02-03", 問いの文="作り物の問い",
                状態=状態, 確認ページへのリンク=リンク)


def _振り(鍵, 先):
    return dict(問いの鍵=鍵, 顧客ID=顧客.自社, 対象="作り物の対象", 反映先=先, 何を="作り物の聞き直し", 値="Q1")


def _本(d):
    return next(i for i, x in d.物.items() if x["name"] == qa.ファイル() and "タブ" in x)


def _前の版(d):
    """1_問い の 問いの文 の右へ 宛先 の列を差し、0_一覧 を外す（前の版の形）。"""
    d.物[_本(d)]["タブ"].pop(移.一覧の型()["名"], None)
    g = d.物[_本(d)]["タブ"][qa.Driveのタブ("問い")]
    j = g[0].index("問いの文") + 1
    for k, r in enumerate(g):
        r.insert(j, "宛先" if k == 0 else "事務所")


def _組む():
    d, r = 組._事務所(
        問い=[_問い("Q1"), _問い("Q2", 状態=qa.取り下げ, リンク="https://example.invalid/作り物"),
              _問い("Q3", 状態=qa.取り下げ)],
        振り=[_振り("P1", 前の待ち), _振り("P2", qa.事務所待ち), _振り("P3", 前の待ち)])
    _前の版(d)
    return d, r


def _写し(d):
    return json.dumps({i: {k: v for k, v in x.items() if k != "版"} for i, x in d.物.items()},
                      ensure_ascii=False, sort_keys=True, default=repr)


def _回す(d, r, *a):
    return _部品(["--根", r, *a], 口=d, 今=今)


def _出た(capsys):
    return json.loads(capsys.readouterr().out)


def _採用欄の案(tmp_path, **振りの違い):
    q = dict(_問い("Q1", 状態=qa.答えた), 仕事="締め", 月ごと="一度")
    source = "答えの原本/作り物.txt"
    a = dict(問いの鍵="Q1", 回答="  作り物の原文\n改行を保つ  ", 回答日="2099-02-03", 答えの原本へのリンク=source)
    f = dict(問いの鍵="Q1", 顧客ID=顧客.自社, 対象="会社", 反映先="締めのルール", 何を="時間.月の所定時間",
             値="150", 効く月="2099-02", 反映済み=型の口.済の字())
    f.update(振りの違い)
    d, r = 組._事務所(問い=[q], 答え=[a], 振り=[f])
    grids = {qa.Driveのタブ(t): d.表を読む(_本(d), 移.範囲(qa.Driveのタブ(t))) for t in qa.タブたち}
    scope = [{"段": "会社", "対象": "会社", "項目": "時間.月の所定時間", "適用": {"単位": "継続", "開始": "2099-02"}}]
    rows = []
    for t, cs in (("問い", {"確認範囲": scope}),
                  ("振り分け", {"答えの原本へのリンク": source, "適用する確認範囲": scope})):
        row, h = grids[qa.Driveのタブ(t)][1], qa.見出し(t)
        rows.append({"役": t, "行": 2, "問いの鍵": "Q1", "前の指紋": qa.採用欄の行指紋(t, row),
                     "前の値": {c: row[h.index(c)] for c in cs}, "補う": cs})
    plan = {"形式": "qa-adoption-fill/1", "前の指紋": qa.採用欄の元指紋(grids), "行": rows}
    path = tmp_path / "作り物の採用欄.json"
    path.write_text(json.dumps(plan, ensure_ascii=False), encoding="utf-8")
    return d, r, path, plan, grids


def test_採用欄の同じ外部計画は一部のセルを書いた中断から再開し二度目は何も書かない(tmp_path, capsys, monkeypatch):
    d, r, path, plan, grids = _採用欄の案(tmp_path)
    expected = qa.採用欄を補う手順(grids, plan)["格子"]
    args = ["--採用欄の補完", str(path)]
    original = d.表へまとめて書く
    target = 移.範囲(qa.Driveのタブ("振り分け"), "K2")

    def 一つ書いて止まる(i, 書く, **kwargs):
        # 束が大きくて分けて送る途中の中断（K2 から始まる行の最初の 1 セルまで入った所で止まる）を作る
        for 範囲, 値 in 書く:
            d.表へ書く(i, 範囲, [[値[0][0]]] if 範囲.split(":")[0] == target else 値)
        raise RuntimeError("作り物の一部適用後の中断")

    before = _写し(d)
    assert _回す(d, r, *args) == 0 and _写し(d) == before
    out = _出た(capsys)
    assert out["採用欄を補うセルの数"] == 3
    monkeypatch.setattr(d, "表へまとめて書く", 一つ書いて止まる)
    assert _回す(d, r, *args, "--当てる", "--印", out["印"]) == 3
    capsys.readouterr()
    histories = [json.loads(x["中身"]) for x in d.物.values() if x["name"].startswith(移.記録の頭)]
    assert [x["状態"] for x in histories] == ["止まった"]
    partial = d.物[_本(d)]["タブ"][qa.Driveのタブ("振り分け")][1]
    assert partial[10] == "答えの原本/作り物.txt" and partial[11] == ""
    monkeypatch.setattr(d, "表へまとめて書く", original)
    assert _回す(d, r, *args) == 0
    out = _出た(capsys)
    assert out["採用欄を補うセルの数"] == 1 and out["採用欄の同値の数"] == 2
    assert _回す(d, r, *args, "--当てる", "--印", out["印"]) == 0
    assert _出た(capsys)["当てた"]["採用欄を補ったセルの数"] == 1
    assert all(d.表を読む(_本(d), 移.範囲(t)) == g for t, g in expected.items())
    before = _写し(d)
    assert _回す(d, r, *args) == 0
    out = _出た(capsys)
    assert out["採用欄を補うセルの数"] == 0 and out["採用欄の同値の数"] == 3
    assert _回す(d, r, *args, "--当てる", "--印", out["印"]) == 0
    assert _出た(capsys)["当てた"] == {"記録": None, "控え": None}
    assert _写し(d) == before


@pytest.mark.parametrize("bad", ["別原本", "範囲外", "別会社", "候補"])
def test_採用欄の補完入口は不正な全体計画なら控えも書かない(tmp_path, capsys, bad):
    changed = {"顧客ID": "C901"} if bad == "別会社" else {"選択肢": "作り物の候補"} if bad == "候補" else {}
    d, r, path, plan, _ = _採用欄の案(tmp_path, **changed)
    if bad == "別原本":
        plan["行"][1]["補う"]["答えの原本へのリンク"] = "答えの原本/未受領.txt"
    elif bad == "範囲外":
        plan["行"][1]["補う"]["適用する確認範囲"] = [{"段": "人", "対象": "E01", "項目": "時間.月の所定時間",
                                                   "適用": {"単位": "継続", "開始": "2099-02"}}]
    path.write_text(json.dumps(plan, ensure_ascii=False), encoding="utf-8")
    before = _写し(d)
    assert _回す(d, r, "--採用欄の補完", str(path), "--当てる", "--印", "作り物") == 2
    assert _写し(d) == before
    assert "読めない:" in capsys.readouterr().err


def test_採用欄の補完は未対象の原文も読戻しで一字違えば完了にしない(tmp_path, capsys, monkeypatch):
    d, r, path, _, _ = _採用欄の案(tmp_path)
    args = ["--採用欄の補完", str(path)]
    original = d.表へまとめて書く

    def 原文の末尾が変わる(i, 書く, **kwargs):   # 書いた直後に、書かないセル（答えの原文）が一字変わる
        original(i, 書く, **kwargs)
        d.物[i]["タブ"][qa.Driveのタブ("答え")][1][qa.見出し("答え").index("回答")] += " "

    assert _回す(d, r, *args) == 0
    stamp = _出た(capsys)["印"]
    monkeypatch.setattr(d, "表へまとめて書く", 原文の末尾が変わる)
    assert _回す(d, r, *args, "--当てる", "--印", stamp) == 3
    capsys.readouterr()
    histories = [json.loads(x["中身"]) for x in d.物.values() if x["name"].startswith(移.記録の頭)]
    assert histories[-1]["状態"] == "止まった"
    assert "読戻しで原文・値・状態・件数" in histories[-1]["止まった"]


def test_乾いた回しは何も書かず_無い列と直す物の数を見せる(capsys):
    d, r = _組む()
    d.物[_本(d)]["タブ"][qa.Driveのタブ("答え")][0].remove("年度")
    前 = _写し(d)
    assert _回す(d, r) == 0
    assert _写し(d) == 前
    out = _出た(capsys)
    assert out["乾いた回し"] is True
    assert out["列が無い"] == {qa.Driveのタブ("答え"): ["年度"]}
    assert out["宛先の列"] == "在る（外す）"
    assert out["お客さん待ちの行の数"] == 2
    assert out["0_一覧"] == "無い（足す）"
    assert out["取り下げた問いのリンクを空ける案（見せるだけ・書かない）"] == {顧客.自社: 1}
    assert "example.invalid" not in json.dumps(out, ensure_ascii=False)


def test_印が無いか違えば書かない(capsys):
    d, r = _組む()
    前 = _写し(d)
    assert _回す(d, r, "--当てる") == 3
    assert _回す(d, r, "--当てる", "--印", "0" * 16) == 3
    assert _写し(d) == 前


def test_当てると宛先を外し待ちを直し一覧を足し_控えと記録を置き_2度目は何もしない(capsys):
    d, r = _組む()
    assert _回す(d, r) == 0
    印 = _出た(capsys)["印"]
    assert _回す(d, r, "--当てる", "--印", 印) == 0
    当 = _出た(capsys)["当てた"]
    assert 当["宛先の列を外した"] and 当["0_一覧を足した"] and 当["お客さん待ちを直した行の数"] == 2
    i = _本(d)
    t = d.物[i]["タブ"]
    問い = t[qa.Driveのタブ("問い")]
    assert "宛先" not in 問い[0]
    assert [c for c in 問い[0] if c] == qa.見出し("問い")
    assert all(len(row) == len(問い[0]) for row in 問い)
    振り = t[qa.Driveのタブ("振り分け")]
    j = 振り[0].index("反映先")
    assert [row[j] for row in 振り[1:]] == [qa.事務所待ち] * 3
    一覧 = next(x for x in 型の口.シートの型("質問と回答")["タブ"] if x.get("形") == "見る")
    assert t[一覧["名"]][0][0] == 一覧["式"]
    assert 一覧["名"] in d.物[i]["守り"]
    名たち = [x["name"] for x in d.物.values()]
    assert any(n.startswith("控え_2099-03-10_093000_") and n.endswith(qa.ファイル()) for n in 名たち)
    記録 = [x for x in d.物.values() if x["name"].startswith(移.記録の頭)]
    assert len(記録) == 1
    # 読む は 0_一覧 を読まず、今の版として読める
    読んだ = qa.読む(t)
    assert [x.鍵 for x in 読んだ.問いたち] == ["Q1", "Q2", "Q3"]
    assert _回す(d, r) == 0
    out = _出た(capsys)
    assert out["宛先の列"] == "無い" and out["お客さん待ちの行の数"] == 0 and out["0_一覧"] == "在る"
    assert _回す(d, r, "--当てる", "--印", out["印"]) == 0
    assert _出た(capsys)["当てた"] == {"記録": None, "控え": None}
    assert len([x for x in d.物.values() if x["name"].startswith(移.記録の頭)]) == 1


def test_要る列が無ければ当てない(capsys):
    d, r = _組む()
    d.物[_本(d)]["タブ"][qa.Driveのタブ("振り分け")][0][0] = "作り物の違う名"
    assert _回す(d, r) == 0
    印 = _出た(capsys)["印"]
    前 = _写し(d)
    assert _回す(d, r, "--当てる", "--印", 印) == 3
    assert _写し(d) == 前


def test_一覧のタブを作った後で止まっても同じ時刻で再開して式まで置く(capsys, monkeypatch):
    d, r = _組む()
    元 = d.式を書く

    def 止まる(*args, **kwargs):
        raise RuntimeError("作り物の式の書込み失敗")

    monkeypatch.setattr(d, "式を書く", 止まる)
    assert _回す(d, r) == 0
    印 = _出た(capsys)["印"]
    assert _回す(d, r, "--当てる", "--印", 印) == 3
    capsys.readouterr()
    一覧 = 移.一覧の型()
    assert d.物[_本(d)]["タブ"][一覧["名"]] == []
    monkeypatch.setattr(d, "式を書く", 元)
    assert _回す(d, r) == 0
    印 = _出た(capsys)["印"]
    assert _回す(d, r, "--当てる", "--印", 印) == 0
    capsys.readouterr()
    assert d.物[_本(d)]["タブ"][一覧["名"]] == [[一覧["式"]]]
    記録 = [x["name"] for x in d.物.values() if x["name"].startswith(移.記録の頭)]
    assert len(記録) == len(set(記録)) == 2


def test_参照の書込み後に止まっても2つの欄は揃い再開で重複しない(capsys, monkeypatch):
    d, r = _組む()
    g = d.物[_本(d)]["タブ"][qa.Driveのタブ("振り分け")]
    j, w = g[0].index("反映先"), g[0].index("何を")
    行 = [""] * len(g[0])
    行[j], 行[w] = "マスタ/支給控除の項目/割増の基礎", "作り物の手当"
    g.append(行)
    元 = d.表へまとめて書く
    対象 = f"'{qa.Driveのタブ('振り分け')}'!"

    def 書いて止まる(i, 書く, **kwargs):   # 束は書けたが応答の前に切れた
        元(i, 書く, **kwargs)
        if any(範囲.startswith(対象) and 範囲.endswith(str(len(g))) for 範囲, _ in 書く):
            raise RuntimeError("作り物の応答前の中断")

    monkeypatch.setattr(d, "表へまとめて書く", 書いて止まる)
    assert _回す(d, r) == 0
    印 = _出た(capsys)["印"]
    assert _回す(d, r, "--当てる", "--印", 印) == 3
    capsys.readouterr()
    assert (g[-1][j], g[-1][w]) == ("マスタ/支給控除の項目/作り物の手当/割増の基礎", "割増の基礎")
    monkeypatch.setattr(d, "表へまとめて書く", 元)
    assert _回す(d, r) == 0
    out = _出た(capsys)
    assert out["前の形の項目の行の振り分けの数"] == 0
    assert _回す(d, r, "--当てる", "--印", out["印"]) == 0


def test_別の有効な反映先へ化けた書込みは読戻しで未完了にする(capsys, monkeypatch):
    d, r = _組む()
    元 = d.表へまとめて書く

    def 違う値を書く(i, 書く, **kwargs):   # 束の中の お客さん待ち→事務所待ち のセルが別の有効な値へ化けて入る
        書く = [(範囲, [[qa.反映しない if v == qa.事務所待ち else v for v in r] for r in 値]) for 範囲, 値 in 書く]
        元(i, 書く, **kwargs)

    monkeypatch.setattr(d, "表へまとめて書く", 違う値を書く)
    assert _回す(d, r) == 0
    印 = _出た(capsys)["印"]
    assert _回す(d, r, "--当てる", "--印", 印) == 3
    記録 = [json.loads(x["中身"]) for x in d.物.values() if x["name"].startswith(移.記録の頭)]
    assert 記録[-1]["状態"] == "止まった"


def test_一覧の式は9列の名と式の道具を持ち_宛先を持たない():
    一覧 = next(x for x in 型の口.シートの型("質問と回答")["タブ"] if x.get("形") == "見る")
    assert 一覧["名"] == "0_一覧" and 一覧["式"].startswith("=ARRAYFORMULA(LET(")
    assert 一覧["見せる列"] == ["問いの鍵", "顧客ID", "聞いた支給月", "状態", "問いの文", "答え", "振り分け", "反映済みの数", "確認ページへのリンク"]
    for x in [*一覧["見せる列"], "LET", "XMATCH", "BYROW", "FILTER", "TEXTJOIN", "SORT"]:
        assert x in 一覧["式"], x
    assert 'IF(ISNUMBER(f("効く月")),TEXT(f("効く月"),"yyyy-mm"),f("効く月"))' in 一覧["式"]
    assert "宛先" not in 一覧["式"]


@pytest.mark.parametrize("表示月, 一致", [("2099-03", True), ("72745", False), ("2099-04", False)])
def test_一覧の効く月は日付の表示字で揃え_シリアルや別月なら全文不一致にする(表示月, 一致):
    問い = {"問いの鍵": "Q1", "顧客ID": 顧客.自社, "問いの文": "作り物の問い", "状態": qa.答えた}
    振り = {"問いの鍵": "Q1", "顧客ID": 顧客.自社, "対象": "1", "反映先": "計算のルール",
            "何を": "社保.標準報酬", "値": "200000", "効く月": "2099-03", "反映済み": "済"}
    格子 = {qa.Driveのタブ(役): [qa.見出し(役), *[[r.get(k, "") for k in qa.見出し(役)] for r in 行]]
            for 役, 行 in (("問い", [問い]), ("答え", []), ("振り分け", [振り]))}
    頭 = 移.一覧の型()["見せる列"]
    表示 = {**問い, "振り分け": f"計算のルール・社保.標準報酬・200000・{表示月}・済", "反映済みの数": "1/1"}
    違い = 移._一覧の値の違い(格子, [頭, [表示.get(k, "") for k in 頭]])
    assert (not 違い) is 一致


@pytest.mark.parametrize("問い", [[], [_問い("Q1")]])
def test_非空の旧一覧式を正本へ直し_問いが空でも再実行で書き直さない(capsys, 問い):
    d, r = 組._事務所(問い=問い)
    一覧 = 移.一覧の型()
    d.物[_本(d)]["タブ"][一覧["名"]] = [['=LET(x,"問いの鍵",x)']]
    assert _回す(d, r) == 0
    案 = _出た(capsys)
    assert 案["0_一覧"] == "旧い式（直す）"
    assert _回す(d, r, "--当てる", "--印", 案["印"]) == 0
    当てた = _出た(capsys)["当てた"]
    assert 当てた["0_一覧の式を直した"] and not 当てた["0_一覧を足した"]
    assert d.表を読む(_本(d), f"{一覧['名']}!A1", 式で=True)[0][0] == 一覧["式"]
    前 = _写し(d)
    assert _回す(d, r) == 0
    案 = _出た(capsys)
    assert 案["0_一覧"] == "在る"
    assert _回す(d, r, "--当てる", "--印", 案["印"]) == 0
    assert _出た(capsys)["当てた"] == {"記録": None, "控え": None}
    assert _写し(d) == 前


def test_一覧の式の書込みが別の非空式になっても読戻しで止まる(capsys, monkeypatch):
    d, r = 組._事務所()
    一覧 = 移.一覧の型()
    d.物[_本(d)]["タブ"][一覧["名"]] = [['=LET(x,"問いの鍵",x)']]
    元 = d.式を書く

    def 化ける(sid, タブ, 式, **kw):
        元(sid, タブ, '=LET(x,"別の値",x)', **kw)

    monkeypatch.setattr(d, "式を書く", 化ける)
    assert _回す(d, r) == 0
    案 = _出た(capsys)
    assert _回す(d, r, "--当てる", "--印", 案["印"]) == 3
    出力 = capsys.readouterr()
    assert "当てる途中で止まった" in 出力.err
    記録 = [json.loads(x["中身"].decode()) for x in d.物.values() if x["name"].startswith(移.記録の頭)]
    assert 記録 and "式の読戻しが型の正本と違う" in 記録[-1]["止まった"]


@pytest.mark.parametrize("違い", ["一致", "見出しだけ", "鍵の重複", "答えの欠け", "候補を実反映に数える"])
def test_正本式でも一覧の表示値が揃わなければ移行を完了しない(違い):
    d, r = 組._移行の事務所(
        問い=[{**_問い("Q1", qa.答えた), "仕事": "計算"}],
        答え=[{"問いの鍵": "Q1", "回答": "作り物の原文\n続き", "回答日": "2099-02-03",
               "答えの原本へのリンク": "https://example.invalid/received"}],
        振り=[{"問いの鍵": "Q1", "顧客ID": 顧客.自社, "対象": "1", "反映先": "計算のルール",
               "何を": "社保.標準報酬", "値": "200000", "反映済み": "済"},
              {"問いの鍵": "Q1", "顧客ID": 顧客.自社, "対象": "1", "反映先": "計算のルール",
               "何を": "社保.標準報酬", "値": "300000", "反映済み": "済", "選択肢": "作り物の別の候補"}])
    表示 = d.物[_本(d)]["計算結果"][移.一覧の型()["名"]]
    if 違い == "見出しだけ":
        del 表示[1:]
    elif 違い == "鍵の重複":
        表示.append(list(表示[1]))
    elif 違い == "答えの欠け":
        表示[1][表示[0].index("答え")] = ""
    elif 違い == "候補を実反映に数える":
        表示[1][表示[0].index("反映済みの数")] = "2/2"
    前 = _写し(d)
    結果 = 組.点.移行を点検(d, r, 当てる用=True)
    不備 = [e for v in 結果.values() for e in v["誤り"] if e["種"] == "質問と回答の一覧が揃わない"]
    assert bool(不備) is (違い != "一致")
    assert _写し(d) == 前
    assert "example.invalid" not in json.dumps(不備, ensure_ascii=False)


def test_式を直しても見出しだけなら未完了で_表示復旧後は再書込みせず再開する(capsys):
    d, r = 組._事務所(問い=[_問い("Q1")])
    一覧 = 移.一覧の型()
    元の表示 = d.物[_本(d)]["計算結果"][一覧["名"]]
    d.物[_本(d)]["タブ"][一覧["名"]] = [['=LET(x,"問いの鍵",x)']]
    d.物[_本(d)]["計算結果"][一覧["名"]] = [元の表示[0]]
    assert _回す(d, r) == 0
    assert _回す(d, r, "--当てる", "--印", _出た(capsys)["印"]) == 3
    capsys.readouterr()
    assert d.表を読む(_本(d), f"{一覧['名']}!A1", 式で=True)[0][0] == 一覧["式"]
    assert _回す(d, r) == 0
    out = _出た(capsys)
    assert out["一覧の表示の違い"]
    assert _回す(d, r, "--当てる", "--印", out["印"]) == 3
    capsys.readouterr()
    d.物[_本(d)]["計算結果"][一覧["名"]] = 元の表示
    前 = _写し(d)
    assert _回す(d, r) == 0
    assert _回す(d, r, "--当てる", "--印", _出た(capsys)["印"]) == 0
    assert _出た(capsys)["当てた"] == {"記録": None, "控え": None}
    assert _写し(d) == 前


def test_正本式の一覧が見出しだけなら版確定を止める(capsys):
    d, r = 組._移行の事務所(問い=[_問い("Q1")])
    d.物[_本(d)]["計算結果"][移.一覧の型()["名"]] = [移.一覧の型()["見せる列"]]
    所 = 型の口.Driveの版の所()
    管 = next(x for x in d.物.values() if x["name"] == 型の口.Driveの名(所["シート"]) and "タブ" in x)
    g = 管["タブ"][型の口.タブの名(所["シート"], 所["タブ"])]
    版の行 = next(row for row in g[1:] if row[0] == 所["項目"])
    版の行[1] = "v0.0.1"
    当 = _読む("一覧表示の版更新", 根 / "道具" / "移しを当てる.py")
    assert 当.main(["--根", r, "--Driveの版を書く", "--当てる"], 口=d, 今=今) == 3
    assert 版の行[1] == "v0.0.1"
    assert "一覧" in capsys.readouterr().err


def test_採用の4列は既存の版更新で空のまま足し_旧原文と履歴と候補を保つ(capsys):
    原本 = "https://example.invalid/received-original"
    d, r = 組._移行の事務所(
        問い=[_問い("Q-history", qa.取り下げ, 原本), _問い("Q-open")],
        答え=[{"問いの鍵": "Q-history", "回答": "作り物の受信原文\n続きも保存", "回答日": "2099-02-03", "答えの原本へのリンク": 原本}],
        振り=[{"問いの鍵": "Q-history", "顧客ID": 顧客.自社, "対象": "会社", "反映先": "反映しない", "値": "作り物の履歴", "反映済み": "済"},
              {"問いの鍵": "Q-open", "顧客ID": 顧客.自社, "対象": "会社", "反映先": "反映しない", "選択肢": "作り物の候補"}])
    ts = d.物[_本(d)]["タブ"]
    足す列 = {qa.Driveのタブ("問い"): ["確認範囲"], qa.Driveのタブ("答え"): ["訂正元"],
             qa.Driveのタブ("振り分け"): ["答えの原本へのリンク", "適用する確認範囲"]}
    前 = {}
    for タブ, 列たち in 足す列.items():
        for 列 in reversed(列たち):
            j = ts[タブ][0].index(列)
            for row in ts[タブ]:
                if len(row) > j:
                    row.pop(j)
        前[タブ] = [list(row) for row in ts[タブ]]
    当 = _読む("採用4列の版更新", 根 / "道具" / "移しを当てる.py")
    assert 当.main(["--根", r, "--Driveの版を書く", "--当てる"], 口=d, 今=今) == 0
    assert json.loads(capsys.readouterr().out)["完了"]
    for タブ, 列たち in 足す列.items():
        後 = ts[タブ]
        assert 後[0] == [*前[タブ][0], *列たち]
        assert len(後) == len(前[タブ])
        for 元, row in zip(前[タブ][1:], 後[1:]):
            assert row[:len(元)] == 元 and not any(row[len(元):])
    表 = qa.読む(ts)
    assert [q.鍵 for q in 表.問いたち] == ["Q-history", "Q-open"]
    assert all(q.確認範囲 == "" and q.月ごと == "" and q.仕事 == "" for q in 表.問いたち)
    assert len(表.答えたち) == 1 and 表.答えたち[0].原本リンク == 原本
    assert 表.問いたち[0].状態 == qa.取り下げ
    assert len(表.振り分けたち) == 1 and 表.振り分けたち[0].反映先 == qa.反映しない
    assert "作り物の候補" in 表.問いたち[1].選択肢の振り分け


@pytest.mark.parametrize("場合, 参照不備", [("未回答", False), ("部分回答", False), ("訂正元無し", True), ("原本不一致", True),
                                           ("確認範囲不正", True), ("訂正元不正", True), ("適用範囲不正", True)])
def test_採用の参照不備だけ移行を止め_通常の未回答と部分回答は残す(場合, 参照不備):
    scope = {"段": "人", "対象": "1", "項目": "社保.標準報酬", "適用": {"単位": "支給月", "開始": "2099-03"}}
    原本 = "https://example.invalid/received"
    問い = {**_問い("Q1"), "仕事": "計算", "確認範囲": qa.確認範囲の字([scope])}
    if 場合 == "確認範囲不正":
        問い["確認範囲"] = "{"
    答え, 振り = [], []
    if 場合 != "未回答":
        a = {"問いの鍵": "Q1", "回答": "作り物の未確定な回答", "回答日": "2099-02-03", "答えの原本へのリンク": 原本}
        if 場合 == "訂正元無し":
            a["訂正元"] = qa.訂正元の字([{"問いの鍵": "Q-not-present", "原本リンク": "https://example.invalid/not-present", "範囲": [scope]}])
        if 場合 == "訂正元不正":
            a["訂正元"] = "{"
        答え.append(a)
    if 場合 in {"原本不一致", "適用範囲不正"}:
        振り.append({"問いの鍵": "Q1", "顧客ID": 顧客.自社, "対象": "1", "反映先": "計算のルール",
                    "何を": "社保.標準報酬", "値": "200000", "効く月": "2099-03", "答えの原本へのリンク": "https://example.invalid/not-received" if 場合 == "原本不一致" else 原本,
                    "適用する確認範囲": "{" if 場合 == "適用範囲不正" else ""})
    d, r = 組._移行の事務所(問い=[問い], 答え=答え, 振り=振り)
    前 = _写し(d)
    結果 = 組.点.移行を点検(d, r, 当てる用=True)
    不備 = [e for v in 結果.values() for e in v["誤り"] if e["種"] == "質問と回答の採用の参照が読めない"]
    assert bool(不備) is 参照不備
    assert _写し(d) == 前
    assert "example.invalid" not in json.dumps(結果, ensure_ascii=False)


def test_項目の行のタブを指す前の形の振り分けを今の形へ直し_どちらとも読める行は直さない(capsys):
    d, r = _組む()
    g = d.物[_本(d)]["タブ"][qa.Driveのタブ("振り分け")]
    j, w = g[0].index("反映先"), g[0].index("何を")
    def 行(鍵, 先, 何を):
        x = [""] * len(g[0])
        x[g[0].index("問いの鍵")], x[j], x[w] = 鍵, 先, 何を
        return x
    g.append(行("P4", "マスタ/支給控除の項目/割増の基礎", "作り物の手当"))     # 前の形（3 つ目が列・何を が項目）
    g.append(行("P5", "マスタ/支給控除の項目/作り物の手当", "割増の基礎"))     # 今の形（3 つ目が項目・何を が列）
    g.append(行("P6", "マスタ/支給控除の項目/作り物の手当/割増の基礎", ""))   # 今の形（4 つの片）
    assert 移.前の形を直す("マスタ/支給控除の項目/割増の基礎", "課税") is None   # 両方が列＝どちらとも読める
    assert 移.前の形を直す("マスタ/会社/割増の基礎", "作り物の手当") is None      # 項目の行のタブでない
    assert qa.マスタの列の外の訳(g[-3][j], g[-3][w])   # 今の版は前の形を止める
    assert _回す(d, r) == 0
    out = _出た(capsys)
    assert out["前の形の項目の行の振り分けの数"] == 1
    assert _回す(d, r, "--当てる", "--印", out["印"]) == 0
    assert _出た(capsys)["当てた"]["前の形の項目の行を直した数"] == 1
    g = d.物[_本(d)]["タブ"][qa.Driveのタブ("振り分け")]
    by = {x[g[0].index("問いの鍵")]: x for x in g[1:]}
    assert (by["P4"][j], by["P4"][w]) == ("マスタ/支給控除の項目/作り物の手当/割増の基礎", "割増の基礎")
    assert qa.マスタの列の外の訳(by["P4"][j], by["P4"][w]) == ""
    assert (by["P5"][j], by["P5"][w]) == ("マスタ/支給控除の項目/作り物の手当", "割増の基礎")
    assert by["P6"][j] == "マスタ/支給控除の項目/作り物の手当/割増の基礎"
    assert _回す(d, r) == 0
    assert _出た(capsys)["前の形の項目の行の振り分けの数"] == 0


def _最初の表の書きで落とす(d, 頭):
    """最初の表の書きの時に 9_履歴 の記録（頭で引く）を写して落とす作り物 → 写しの dict（"記録": [記録の中身]）。"""
    見た = {}
    for m in ("表へ書く", "表へまとめて書く", "表へ足す", "タブを足す", "行を消す", "式を書く", "格子を広げる"):
        def 落ちる(*a, **k):
            見た.setdefault("記録", [json.loads(x["中身"]) for x in d.物.values() if x["name"].startswith(頭)])
            raise RuntimeError("作り物の落ち")
        setattr(d, m, 落ちる)
    return 見た


def _記録たち(d, 頭):
    return [json.loads(x["中身"]) for x in d.物.values() if x["name"].startswith(頭)]


def test_最初の書きの前に控えの名つきの当て中の記録が在り_落ちたら同じ記録を止まったにする(capsys):
    d, r = _組む()
    assert _回す(d, r) == 0
    印 = _出た(capsys)["印"]
    見た = _最初の表の書きで落とす(d, 移.記録の頭)
    try:
        rc = _回す(d, r, "--当てる", "--印", 印)
    except RuntimeError:
        rc = None
    assert rc != 0
    assert len(見た["記録"]) == 1 and 見た["記録"][0]["状態"].startswith("当て中") and 見た["記録"][0].get("控え")
    後 = _記録たち(d, 移.記録の頭)
    assert len(後) == 1 and 後[0]["状態"] == "止まった" and 後[0]["控え"] == 見た["記録"][0]["控え"]


# ── 古い「聞いている」（2026-12-04 の差し替えで前の版に残った問い）と 3_振り分け の 回答日 ──

_頁 = "https://example.invalid/作り物の確認ページ"


def _確認ページの行(d, 行たち):
    """作り物の管理表に 確認ページ のタブを置く（行たち = [(リンク, 状況の役)]）。"""
    from 管理表 import 管理表 as 表
    k = next(i for i, x in d.物.items() if x["name"] == 型の口.Driveの名("管理表") and "タブ" in x)
    h = 表.見出し("確認ページ")
    格子 = [list(h)]
    for リンク, 役 in 行たち:
        r = [""] * len(h)
        r[h.index("顧客ID")], r[h.index("確認ページ")] = 顧客.自社, リンク
        r[h.index("状況")] = 表.値の字("確認ページ", "状況", 役)
        格子.append(r)
    d.物[k]["タブ"][表.Driveのタブ("確認ページ")] = 格子


def _状態(d):
    g = d.物[_本(d)]["タブ"][qa.Driveのタブ("問い")]
    j = g[0].index("状態")
    return {r[0]: r[j] for r in g[1:]}


def _古い問いの事務所():
    d, r = 組._事務所(
        問い=[_問い("Q-配る前", qa.聞いている),                       # リンクが空 → まだ聞いていない
              _問い("Q-古い", qa.聞いている, _頁 + "/前"),              # 前の版（差し替え）→ 取り下げ
              _問い("Q-今", qa.聞いている, _頁 + "/今"),                # 今の版（お答え待ち）→ そのまま
              _問い("Q-答え在り", qa.聞いている, _頁 + "/前"),          # 前の版でも答えが在る → 決められない
              _問い("Q-ページ無し", qa.聞いている, _頁 + "/無い")],     # 管理表に行が無い → 決められない
        答え=[{"問いの鍵": "Q-答え在り", "回答": "作り物の答え", "回答日": "2099-02-05", "答えの原本へのリンク": "答えの原本/作り物1.txt"}])
    _確認ページの行(d, [(_頁 + "/前", "待ち"), (_頁 + "/前", "差し替え"), (_頁 + "/今", "待ち")])
    return d, r


def test_古い聞いているは差し替えた前の版だけ取り下げ_配る前はまだ聞いていないへ戻し_決められない物は書かない(capsys):
    d, r = _古い問いの事務所()
    前 = _写し(d)
    assert _回す(d, r) == 0 and _写し(d) == 前                     # 乾いた回しは書かない
    out = _出た(capsys)
    assert out["古い聞いているをまだ聞いていないへ戻す数"] == 1 and out["古い聞いているを取り下げる数"] == 1
    assert out["古い聞いているで決められない数（見せるだけ・書かない）"] == {顧客.自社: 2}
    assert _回す(d, r, "--当てる", "--印", out["印"]) == 0
    当てた = _出た(capsys)["当てた"]
    assert 当てた["古い聞いているを取り下げた数"] == 1 and 当てた["まだ聞いていないへ戻した数"] == 1
    assert _状態(d) == {"Q-配る前": qa.まだ聞いていない, "Q-古い": qa.取り下げ, "Q-今": qa.聞いている,
                      "Q-答え在り": qa.聞いている, "Q-ページ無し": qa.聞いている}
    # 下げた記録は 9_履歴 に 問い の取り下げと同じ形で残る（id・URL・問いの文は入れない）
    記録 = [x for x in d.物.values() if x["name"] == 当てた["取り下げた記録"]]
    assert len(記録) == 1
    本文 = json.loads(記録[0]["中身"])
    assert [(x["問いの鍵"], x["する"], x["種類"]) for x in 本文["記録"]] == [("Q-古い", "取り下げ", "要らなくなった")]
    assert "example.invalid" not in 記録[0]["中身"] if isinstance(記録[0]["中身"], str) else b"example.invalid" not in 記録[0]["中身"]
    # 2 度目: 直す物は無い（決められない 2 問は見せるだけ）
    assert _回す(d, r) == 0
    out = _出た(capsys)
    assert out["古い聞いているを取り下げる数"] == 0 and out["古い聞いているをまだ聞いていないへ戻す数"] == 0


def test_古い聞いているは宛先の列を外す時も状態の列を正しく直す(capsys):
    d, r = 組._事務所(問い=[_問い("Q1", qa.聞いている), _問い("Q2", qa.聞いている, _頁 + "/前")])
    _確認ページの行(d, [(_頁 + "/前", "差し替え")])
    _前の版(d)
    assert _回す(d, r) == 0
    out = _出た(capsys)
    assert _回す(d, r, "--当てる", "--印", out["印"]) == 0
    当てた = _出た(capsys)["当てた"]
    assert 当てた["宛先の列を外した"] and 当てた["古い聞いているを取り下げた数"] == 1
    assert qa.見出し("問い") == d.物[_本(d)]["タブ"][qa.Driveのタブ("問い")][0][:len(qa.見出し("問い"))]
    assert _状態(d) == {"Q1": qa.まだ聞いていない, "Q2": qa.取り下げ}


def test_読んだ時刻の確認の古い問いは前の版でも下げない(capsys):
    from 入口 import 口 as 入口の口
    文 = 入口の口.読んだ時刻の確認の質問("出", "手書き", "0a1b2c")
    q = _問い("Q-時刻", qa.聞いている, _頁 + "/前")
    q["問いの文"] = 文
    d, r = 組._事務所(問い=[q])
    _確認ページの行(d, [(_頁 + "/前", "差し替え")])
    assert _回す(d, r) == 0
    out = _出た(capsys)
    assert out["古い聞いているを取り下げる数"] == 0
    assert out["古い聞いているで決められない数（見せるだけ・書かない）"] == {顧客.自社: 1}


def _人の決め(tmp_path, 決め, **他):
    f = tmp_path / "人の決め.json"
    f.write_text(json.dumps({"決め": 決め, **他}, ensure_ascii=False), encoding="utf-8")
    return str(f)


def _下げる(鍵, 訳="要らなくなった：作り物の人の判断で取り下げ", **他):
    return {"問いの鍵": 鍵, "する": "取り下げ", "訳": 訳, **他}


def test_人が決めた取り下げは決められない古い問いだけを下げ同じ形の記録を置く(capsys, tmp_path):
    d, r = 組._事務所(問い=[_問い("Q-ページ無し", qa.聞いている, _頁 + "/無い"),
                          _問い("Q-残す", qa.聞いている, _頁 + "/無い")])
    f = _人の決め(tmp_path, [_下げる("Q-ページ無し")])
    前 = _写し(d)
    assert _回す(d, r, "--人が決めた扱い", f) == 0 and _写し(d) == 前
    out = _出た(capsys)
    assert out["古い聞いているを取り下げる数"] == 1
    assert out["古い聞いているで決められない数（見せるだけ・書かない）"] == {顧客.自社: 1}
    # 人の入力なしの印とは違う（入力を変えて当てれば止まる）
    assert _回す(d, r) == 0 and _出た(capsys)["印"] != out["印"]
    assert _回す(d, r, "--当てる", "--印", out["印"]) == 3 and _写し(d) == 前
    capsys.readouterr()
    assert _回す(d, r, "--人が決めた扱い", f, "--当てる", "--印", out["印"]) == 0
    当てた = _出た(capsys)["当てた"]
    assert 当てた["古い聞いているを取り下げた数"] == 1
    assert _状態(d) == {"Q-ページ無し": qa.取り下げ, "Q-残す": qa.聞いている}
    記録 = [x for x in d.物.values() if x["name"] == 当てた["取り下げた記録"]]
    本文 = json.loads(記録[0]["中身"])
    assert [(x["問いの鍵"], x["する"], x["種類"], x["訳"]) for x in 本文["記録"]] == [
        ("Q-ページ無し", "取り下げ", "要らなくなった", "要らなくなった：作り物の人の判断で取り下げ")]
    # 2 度目: 下げた問いはもう 決められない に無い＝同じ入力は止まる（打ち直しで黙って通らない）
    assert _回す(d, r, "--人が決めた扱い", f) == 2
    assert "決められない" in capsys.readouterr().err


def test_人が決めた取り下げも答えた問い_種類の外の訳_読んだ時刻の確認は止めて何も書かない(capsys, tmp_path):
    from 入口 import 口 as 入口の口
    d, r = _古い問いの事務所()
    q = _問い("Q-時刻", qa.聞いている, _頁 + "/無い")
    q["問いの文"] = 入口の口.読んだ時刻の確認の質問("出", "手書き", "0a1b2c")
    d2, r2 = 組._事務所(問い=[q])
    前 = _写し(d)
    for 渡す, 字 in (("Q-答え在り", "答えが在る"), ("Q-今", "決められない"), ("Q-知らない", "決められない")):
        assert _回す(d, r, "--人が決めた扱い", _人の決め(tmp_path, [_下げる(渡す)])) == 2 and _写し(d) == 前
        assert 字 in capsys.readouterr().err
    assert _回す(d, r, "--人が決めた扱い", _人の決め(tmp_path, [_下げる("Q-ページ無し", 訳="マスタへ書いた")])) == 2
    capsys.readouterr()
    assert _回す(d2, r2, "--人が決めた扱い", _人の決め(tmp_path, [_下げる("Q-時刻")])) == 2
    assert "オーナーの言葉" in capsys.readouterr().err
    assert _回す(d2, r2, "--人が決めた扱い", _人の決め(tmp_path, [_下げる("Q-時刻")], オーナーの言葉="作り物: 下げてよい")) == 0
    assert _出た(capsys)["古い聞いているを取り下げる数"] == 1


def test_人が決めた取り下げの重なりと出し直しは月次と同じく指す問いを照らす(capsys, tmp_path):
    d, r = 組._事務所(問い=[_問い("Q901", qa.聞いている, _頁 + "/無い"), _問い("Q902", qa.聞いている, _頁 + "/無い"),
                          _問い("Q903", qa.まだ聞いていない), _問い("Q904", qa.取り下げ)])
    前 = _写し(d)
    無い = "1_問い に在るほかの問い（この当てるで下げない問い）の鍵が無い"
    for 決め, 字 in (([_下げる("Q901", "重なり：Q999")], 無い),                    # 指す問いが 1_問い に無い
                     ([_下げる("Q901", "出し直し：Q901")], 無い),                  # 自分を指す
                     ([_下げる("Q901", "重なり：Q902"), _下げる("Q902")], 無い),   # 今いっしょに下げる問いを指す
                     ([_下げる("Q901", "重なり：Q904")], "Q904 も取り下げてある")):  # 指す問いがもう取り下げ
        assert _回す(d, r, "--人が決めた扱い", _人の決め(tmp_path, 決め)) == 2 and _写し(d) == 前
        err = capsys.readouterr().err
        assert "人が決めた扱いを当てない" in err and 字 in err
    assert _回す(d, r, "--人が決めた扱い", _人の決め(tmp_path, [_下げる("Q901", "出し直し：Q903")])) == 0
    assert _出た(capsys)["古い聞いているを取り下げる数"] == 1


def test_人が決めた取り下げの指す問いは当てた後の姿で照らす_差し替えで自動で下げる問いを指せない(capsys, tmp_path):
    d, r = 組._事務所(問い=[_問い("Q911", qa.聞いている, _頁 + "/前"), _問い("Q912", qa.聞いている, _頁 + "/無い"),
                          _問い("Q913", qa.まだ聞いていない)])
    _確認ページの行(d, [(_頁 + "/前", "差し替え")])
    前 = _写し(d)
    assert _回す(d, r, "--人が決めた扱い", _人の決め(tmp_path, [_下げる("Q912", "重なり：Q911")])) == 2 and _写し(d) == 前
    assert "この当てるで下げない問い" in capsys.readouterr().err
    assert _回す(d, r, "--人が決めた扱い", _人の決め(tmp_path, [_下げる("Q912", "重なり：Q913")])) == 0
    assert _出た(capsys)["古い聞いているを取り下げる数"] == 2


def test_古い問いの答えと済でない振り分けは鍵の書き方の違いを同じ問いに読み_顧客IDで分ける(capsys, tmp_path):
    d, r = 組._事務所(
        問い=[_問い("Q921-01", qa.聞いている, _頁 + "/無い"), _問い("Q922-01", qa.聞いている, _頁 + "/無い"),
              _問い("Q923-01", qa.聞いている, _頁 + "/無い")],
        答え=[{"問いの鍵": "Q921_01", "回答": "作り物の答え", "回答日": "2099-02-05", "答えの原本へのリンク": "答えの原本/作り物1.txt"}],
        振り=[_振りの答え("Q922_01", "答えの原本/2.txt", 反映済み=""),
              _振りの答え("Q923_01", "答えの原本/3.txt", 反映済み="", 顧客ID="作り物の別の会社"),
              _振りの答え("Q923_01", "答えの原本/4.txt", 反映済み="", 反映先=qa.反映しない)])
    前 = _写し(d)
    for 鍵, 字 in (("Q921-01", "答えが在る"), ("Q922-01", "済でない振り分け")):
        assert _回す(d, r, "--人が決めた扱い", _人の決め(tmp_path, [_下げる(鍵)])) == 2 and _写し(d) == 前
        assert 字 in capsys.readouterr().err
    assert _回す(d, r, "--人が決めた扱い", _人の決め(tmp_path, [{"問いの鍵": "Q921-01", "する": "答えた", "訳": "作り物"}])) == 0
    capsys.readouterr()
    # 別の会社の振り分けと 反映しない の振り分けは、この問いを止めない
    assert _回す(d, r, "--人が決めた扱い", _人の決め(tmp_path, [_下げる("Q923-01")])) == 0
    assert _出た(capsys)["古い聞いているを取り下げる数"] == 1


def test_人が決めた取り下げは管理表の確認ページが答えたなら止める(capsys, tmp_path):
    d, r = 組._事務所(問い=[_問い("Q931", qa.聞いている, _頁 + "/答"), _問い("Q932", qa.聞いている, _頁 + "/無い")])
    _確認ページの行(d, [(_頁 + "/答", "答えた")])
    前 = _写し(d)
    assert _回す(d, r, "--人が決めた扱い", _人の決め(tmp_path, [_下げる("Q931")])) == 2 and _写し(d) == 前
    assert "もうお答えいただいた" in capsys.readouterr().err
    assert _回す(d, r, "--人が決めた扱い", _人の決め(tmp_path, [_下げる("Q932")])) == 0


def test_人が決めた答えたは答えの行が在る問いだけ_聞き直すは答えの無い問いだけ_訳は記録に残る(capsys, tmp_path):
    d, r = _古い問いの事務所()
    前 = _写し(d)
    for 決め, 字 in (([{"問いの鍵": "Q-ページ無し", "する": "答えた", "訳": "作り物"}], "答えの行が無い"),
                     ([{"問いの鍵": "Q-答え在り", "する": "聞き直す", "訳": "作り物"}], "答えの行が在る"),
                     ([{"問いの鍵": "Q-答え在り", "する": "答えた", "訳": ""}], "訳が空"),
                     ([{"問いの鍵": "Q-答え在り", "する": "残す", "訳": "作り物"}], "どれでもない")):
        assert _回す(d, r, "--人が決めた扱い", _人の決め(tmp_path, 決め)) == 2 and _写し(d) == 前
        assert 字 in capsys.readouterr().err
    f = _人の決め(tmp_path, [{"問いの鍵": "Q-答え在り", "する": "答えた", "訳": "作り物: 答えを読んだ"},
                           {"問いの鍵": "Q-ページ無し", "する": "聞き直す", "訳": "作り物: 次のページで聞く"}])
    assert _回す(d, r, "--人が決めた扱い", f) == 0
    out = _出た(capsys)
    assert out["古い聞いているを答えたにする数"] == 1 and out["古い聞いているをまだ聞いていないへ戻す数"] == 2
    assert out["古い聞いているで決められない数（見せるだけ・書かない）"] == {}
    assert _回す(d, r, "--人が決めた扱い", f, "--当てる", "--印", out["印"]) == 0
    当てた = _出た(capsys)["当てた"]
    assert 当てた["古い聞いているを答えたにした数"] == 1 and 当てた["まだ聞いていないへ戻した数"] == 2
    assert _状態(d) == {"Q-配る前": qa.まだ聞いていない, "Q-古い": qa.取り下げ, "Q-今": qa.聞いている,
                      "Q-答え在り": qa.答えた, "Q-ページ無し": qa.まだ聞いていない}
    移した = [x for x in d.物.values() if x["name"].startswith("質問と回答を移した記録_")]
    本文 = json.loads(移した[-1]["中身"])
    assert [(x["問いの鍵"], x["する"], x["訳"]) for x in 本文["人が決めた扱い"]] == [
        ("Q-答え在り", "答えた", "作り物: 答えを読んだ"), ("Q-ページ無し", "聞き直す", "作り物: 次のページで聞く")]


def _振りの答え(鍵, 原本, **他):
    return {**dict(問いの鍵=鍵, 顧客ID=顧客.自社, 対象="会社", 反映先="締めのルール", 何を="時間.月の所定時間", 値="150",
                   効く月="2099-02", 反映済み=型の口.済の字(), 答えの原本へのリンク=原本), **他}


def _回答日の列を外す(d):
    g = d.物[_本(d)]["タブ"][qa.Driveのタブ("振り分け")]
    j = g[0].index("回答日")
    for row in g:
        if len(row) > j:
            row.pop(j)


def test_回答日の列を起こし_答えの原本と問いの鍵が合う1つの日だけ埋め_2度目は何もしない(capsys):
    d, r = 組._事務所(
        問い=[_問い("Q1", qa.答えた), _問い("Q2", qa.答えた), _問い("Q3", qa.答えた), _問い("Q4", qa.答えた)],
        答え=[{"問いの鍵": "Q1", "回答": "作り物", "回答日": "2099-02-05", "答えの原本へのリンク": "答えの原本/1.txt"},
              {"問いの鍵": "Q2", "回答": "作り物", "回答日": "2099-02-06", "答えの原本へのリンク": "答えの原本/2.txt"},
              {"問いの鍵": "Q2", "回答": "作り物の訂正", "回答日": "2099-02-07", "答えの原本へのリンク": "答えの原本/2.txt"},
              {"問いの鍵": "Q4", "回答": "作り物", "回答日": "2099-02-08", "答えの原本へのリンク": "答えの原本/4.txt"}],
        振り=[_振りの答え("Q1", "答えの原本/1.txt"),             # 1 つに決まる → 埋める
              _振りの答え("Q2", "答えの原本/2.txt"),             # 同じ原本に 2 つの日 → 決まらない（空のまま）
              _振りの答え("Q3", ""),                            # 原本が無い → 空のまま
              _振りの答え("Q4", "答えの原本/4.txt", 選択肢="作り物の候補", 反映済み="")])   # 候補の行 → 空のまま
    _回答日の列を外す(d)
    前 = _写し(d)
    assert _回す(d, r) == 0 and _写し(d) == 前
    out = _出た(capsys)
    assert out["回答日の列"] == "無い（起こす）" and out["回答日を埋める行の数"] == 1
    assert _回す(d, r, "--当てる", "--印", out["印"]) == 0
    当てた = _出た(capsys)["当てた"]
    assert 当てた["回答日の列を起こした"] and 当てた["回答日を埋めた行の数"] == 1
    g = d.物[_本(d)]["タブ"][qa.Driveのタブ("振り分け")]
    j = g[0].index("回答日")
    assert [r[j] if len(r) > j else "" for r in g[1:]] == ["2099-02-05", "", "", ""]
    assert _回す(d, r) == 0
    out = _出た(capsys)
    assert out["回答日の列"] == "在る" and out["回答日を埋める行の数"] == 0
    assert _回す(d, r, "--当てる", "--印", out["印"]) == 0
    assert _出た(capsys)["当てた"] == {"記録": None, "控え": None}


def test_回答日の列を起こす所に字が在れば書かない(capsys):
    d, r = 組._事務所(問い=[_問い("Q1", qa.答えた)],
                     答え=[{"問いの鍵": "Q1", "回答": "作り物", "回答日": "2099-02-05", "答えの原本へのリンク": "答えの原本/1.txt"}],
                     振り=[_振りの答え("Q1", "答えの原本/1.txt")])
    _回答日の列を外す(d)
    g = d.物[_本(d)]["タブ"][qa.Driveのタブ("振り分け")]
    n = len([h for h in g[0] if h])
    g[1] += [""] * (n + 1 - len(g[1]))
    g[1][n] = "作り物の手書き"
    前 = _写し(d)
    assert _回す(d, r) == 0
    out = _出た(capsys)
    assert out["回答日の列"].startswith("起こせない") and _写し(d) == 前


def test_当てるは質問と回答へ1度のまとめた書きで直し_読み返しはタブ全部を1度で読む(capsys):
    d, r = _組む()
    assert _回す(d, r) == 0
    印 = _出た(capsys)["印"]
    d.呼びを数え直す()
    assert _回す(d, r, "--当てる", "--印", 印) == 0
    数 = d.呼びの数()
    # 問い・振り分けの何行を直しても書きは 1 度・塊も 1 つ（前の値の確かめと読み返しは塊ごとに口の中で 1 度）
    assert 数.get("表へまとめて書く") == 1 and 数.get("表へまとめて書く の塊") == 1 and not 数.get("表へ書く") and not 数.get("表へ足す")
