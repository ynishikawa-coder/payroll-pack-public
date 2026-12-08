"""見張り: 道具/移し/答えの表.py（道具/移しを当てる.py --部品 答えの表）が、前の版の 質問と回答 の 3 タブを 2 タブへ移すこと。
前の形・2 度目・外す前に止まった後の続き・解けない時（書かずに止める）を作り物の事務所で見る。値は全部作り物。"""
import hashlib
import importlib.util
import json
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

from drive口.作り物 import 作り物のDrive
import 作り物の顧客ID as 顧客  # noqa: E402

根 = Path(__file__).resolve().parents[2]


def _読む(名, path):
    s = importlib.util.spec_from_file_location(名, path)
    m = importlib.util.module_from_spec(s)
    s.loader.exec_module(m)
    return m


当 = _読む("移しを当てる_答えの表", 根 / "道具" / "移しを当てる.py")
移 = _読む("答えの表の移し", 根 / "道具" / "移し" / "答えの表.py")
組 = _読む("移しの点検の試験_答えの表", Path(__file__).with_name("test_作り物_移しの点検.py"))
組.書けない作り物 = 作り物のDrive
今 = datetime(2099, 3, 10, 9, 30, 0, tzinfo=ZoneInfo("Asia/Tokyo"))
社 = 顧客.自社

# 前の形の見出し（型が 2 タブになった後も、この試験は前の形をここで持つ）
問いの頭 = ["問いの鍵", "顧客ID", "聞いた支給月", "聞いた日", "問いの文", "状態", "仕事", "確認ページへのリンク", "月ごと",
          "確認範囲", "前提"]
答えの頭 = ["問いの鍵", "回答", "回答日", "答えの原本へのリンク", "年度", "訂正元"]
振りの頭 = ["問いの鍵", "顧客ID", "対象", "反映先", "何を", "値", "効く月", "反映済み", "反映した日", "選択肢",
          "答えの原本へのリンク", "適用する確認範囲", "前の行", "回答日"]


def _行(頭, **v):
    return [v.get(c, "") for c in 頭]


def _問い(鍵, 状態, **v):
    return _行(問いの頭, 問いの鍵=鍵, 顧客ID=社, 聞いた支給月="2099-02", 聞いた日="2099-02-03", 問いの文="作り物の問い",
              状態=状態, 仕事="締め", **v)


def _振り(鍵, 何を, 値, **v):
    return {"問いの鍵": 鍵, "顧客ID": 社, "対象": "会社", "反映先": "締めのルール", "何を": 何を, "値": 値,
            "効く月": "2099-02", "答えの原本へのリンク": "作り物の原本/1", **v}


def _指紋(r):
    列 = ("問いの鍵", "顧客ID", "対象", "反映先", "何を", "値", "効く月", "答えの原本へのリンク", "適用する確認範囲", "前の行")
    字 = json.dumps([r.get(c, "").strip() for c in 列], ensure_ascii=False, separators=(",", ":"))
    return hashlib.sha256(字.encode("utf-8")).hexdigest()


def _前の行(する, r):
    return json.dumps({"する": する, "指す": _指紋(r)}, ensure_ascii=False)


def _前の形の振り():
    a = _振り("Q1", "時間.月の所定時間", "150")
    b = _振り("Q1", "時間.月の所定時間", "160", 前の行=_前の行("書き直す", a), 回答日="2099-02-05")
    候補 = _振り("Q2", "時間.月の所定時間", "170", 選択肢="作り物の甲", 答えの原本へのリンク="")
    c = _振り("Q1", "作り物の項目", "1")
    d = _振り("Q1", "作り物の項目", "1", 前の行=_前の行("取り消す", c))
    return [a, b, 候補, c, d]


def _シート(d):
    return next(i for i, x in d.物.items() if x["name"] == "質問と回答" and "タブ" in x)


def _前の形の事務所(振り=None, 問い=None):
    d, r = 組._事務所()
    t = d.物[_シート(d)]["タブ"]
    t["1_問い"] = [list(問いの頭), *(問い or [
        _問い("Q1", "答えた"), _問い("Q2", "聞いている"), _問い("Q3", "取り下げ"), _問い("Q4", "答えた")])]
    t["2_答え"] = [list(答えの頭),
                  _行(答えの頭, 問いの鍵="Q1", 回答="  作り物の答え\n改行  ", 回答日="2099-02-03", 答えの原本へのリンク="作り物の原本/1",
                     年度="2099"),
                  _行(答えの頭, 問いの鍵="Q4", 回答="作り物の答え 4", 回答日="2099-02-04", 答えの原本へのリンク="作り物の原本/4",
                     年度="2099")]
    t["3_振り分け"] = [list(振りの頭), *(_行(振りの頭, **x) for x in (振り if 振り is not None else _前の形の振り()))]
    return d, r


def _写し(d):
    return json.dumps({i: {k: v for k, v in x.items() if k != "版"} for i, x in d.物.items()},
                      ensure_ascii=False, sort_keys=True, default=repr)


def _回す(d, r, *a, capsys):
    n = 当.main(["--部品", "答えの表", "--根", r, *a], 口=d, 今=今)
    c = capsys.readouterr()
    return n, (json.loads(c.out) if c.out.strip() else None), c.err


def _当てる(d, r, capsys):
    n, out, err = _回す(d, r, capsys=capsys)
    assert n == 0, err
    n, out2, err = _回す(d, r, "--当てる", "--印", out["印"], capsys=capsys)
    return n, out, out2, err


def _表(d, タブ):
    g = d.物[_シート(d)]["タブ"][タブ]
    return [{c: (r[i] if i < len(r) else "") for i, c in enumerate(g[0])} for r in g[1:] if any(str(v).strip() for v in r)]


def _記録たち(d):
    return [json.loads(x["中身"]) for x in d.物.values() if x["name"].startswith(移.記録の頭)]


def test_前の形を2タブへ移し数が合えば3_振り分けを外す(capsys):
    d, r = _前の形の事務所()
    前 = _写し(d)
    n, out, err = _回す(d, r, capsys=capsys)
    assert n == 0, err
    assert _写し(d) == 前   # 乾いた回しは書かない
    assert out["解けない"] == []
    assert out["移す前の数"] == {社: {"答え": 2, "行": 4, "開いた問い": 1}}
    # 振り分けの無い答え（Q4）も 反映しない の行で移す＝答えを落とさず、答えた問いを開き直さない
    assert out["移した後の数"] == {社: {"答え": 2, "行": 5, "開いた問い": 1}}
    assert out["不備の数"] == {}
    assert out["振り分けの無い答えを反映しないで移す行の数"] == {社: 1}
    assert "作り物の答え" not in json.dumps(out, ensure_ascii=False)   # 出す字に原文を入れない
    n, _, out2, err = _当てる(d, r, capsys)
    assert n == 0, err
    t = d.物[_シート(d)]["タブ"]
    assert "3_振り分け" not in t
    assert t["1_問い"][0][:10] == list(移.新しい問いの頭) and "状態" not in t["1_問い"][0] and "仕事" not in t["1_問い"][0]
    問い = {x["問いの鍵"]: x for x in _表(d, "1_問い")}
    assert 問い["Q3"]["取り下げ"] == "2099-03-10 移す前に取り下げ済み" and 問い["Q1"]["取り下げ"] == ""
    assert json.loads(問い["Q2"]["前提"]) == {"振り分けの候補": {"作り物の甲": [
        {"対象": "会社", "書き先": "締めのルール", "何を": "時間.月の所定時間", "値": "170", "効く月": "2099-02"}]}}
    答え = _表(d, "2_答え")
    assert t["2_答え"][0] == list(移.新しい答えの頭)
    assert [(x["答えの番号"], x["書き先"], x["値"], x["訂正する番号"]) for x in 答え] == [
        ("A000001", "締めのルール", "150", ""), ("A000002", "締めのルール", "160", "A000001"),
        ("A000003", "締めのルール", "1", ""), ("A000004", "反映しない", "1", "A000003"), ("A000005", "反映しない", "", "")]
    assert [x["答えの原文"] for x in 答え] == ["  作り物の答え\n改行  "] * 4 + ["作り物の答え 4"]
    assert {x["年度"] for x in 答え} == {"2099"}
    assert [x["回答日"] for x in 答え] == ["2099-02-03", "2099-02-05", "2099-02-03", "2099-02-03", "2099-02-04"]
    assert (答え[4]["問いの鍵"], 答え[4]["顧客ID"], 答え[4]["答えの原本へのリンク"]) == ("Q4", 社, "作り物の原本/4")
    記録 = _記録たち(d)
    assert [x["状態"] for x in 記録] == ["済んだ"]
    assert 記録[0]["不備"] == []
    assert out2["当てた"]["外したタブ"] == "3_振り分け"
    # 2 度目は何もしない
    後 = _写し(d)
    n, out, err = _回す(d, r, capsys=capsys)
    assert n == 0 and out["形"].startswith("今の形"), err
    n, out2, err = _回す(d, r, "--当てる", "--印", out["印"], capsys=capsys)
    assert n == 0 and out2["当てた"] == {"記録": None, "控え": None} and _写し(d) == 後


def test_書いた後で外す前に止まったら同じ命令で続きから外す(capsys):
    d, r = _前の形の事務所()
    n, out, err = _回す(d, r, capsys=capsys)
    assert n == 0, err
    案 = 移.案を組む(d, r, 今=今)

    def 止まる(*a):
        raise RuntimeError("作り物: 外す前に止まる")
    try:
        移.当てる(d, r, 案, 外す=止まる, 今=今)
        raise AssertionError("止まらなかった")
    except 移.止める:
        pass
    assert "3_振り分け" in d.物[_シート(d)]["タブ"] and [x["状態"] for x in _記録たち(d)] == ["止まった"]
    n, out, err = _回す(d, r, capsys=capsys)
    assert n == 0 and out["形"].startswith("移した後に"), err
    assert out["今の数"] == {社: {"答え": 2, "行": 5, "開いた問い": 1}}
    n, out2, err = _回す(d, r, "--当てる", "--印", out["印"], capsys=capsys)
    assert n == 0, err
    assert "3_振り分け" not in d.物[_シート(d)]["タブ"]
    assert sorted(x["状態"] for x in _記録たち(d)) == ["止まった", "済んだ"]
    n, out, err = _回す(d, r, capsys=capsys)
    assert n == 0 and out["形"].startswith("今の形"), err


def test_続きは記録が無ければ外さない(capsys):
    d, r = _前の形の事務所()
    案 = 移.案を組む(d, r, 今=今)
    try:
        移.当てる(d, r, 案, 外す=lambda *a: (_ for _ in ()).throw(RuntimeError("作り物")), 今=今)
    except 移.止める:
        pass
    for x in [i for i, v in d.物.items() if v["name"].startswith(移.記録の頭)]:
        del d.物[x]
    n, out, err = _回す(d, r, capsys=capsys)
    assert n == 0, err
    前 = _写し(d)
    n, _, err = _回す(d, r, "--当てる", "--印", out["印"], capsys=capsys)
    assert n == 3 and "移した記録" in err and "3_振り分け" in d.物[_シート(d)]["タブ"]
    assert _写し(d) == 前


def test_解けない時は書かずに止める(capsys):
    a = _振り("Q1", "時間.月の所定時間", "150")
    for 振り, 訳 in (
            ([a, _振り("Q1", "x", "1", 前の行=json.dumps({"する": "書き直す", "指す": "0" * 64}))], "指す行が無い"),
            ([a, _振り("Q1", "x", "1", 前の行="壊れた")], "前の行 が読めない"),
            ([a, _振り("Q9", "x", "1", 選択肢="作り物の甲")], "その問いが"),
            ([a, _振り("Q1", "x", "1", 適用する確認範囲="壊れた")], "適用する確認範囲 が読めない")):
        d, r = _前の形の事務所(振り=振り)
        前 = _写し(d)
        n, out, err = _回す(d, r, capsys=capsys)
        assert n == 3 and any(訳 in x for x in out["解けない"]), (訳, out)
        n, _, err = _回す(d, r, "--当てる", "--印", out["印"], capsys=capsys)
        assert n == 3 and _写し(d) == 前


def test_同じ答えの原文が割れると書かずに止める(capsys):
    d, r = _前の形の事務所()
    t = d.物[_シート(d)]["タブ"]
    t["2_答え"].append(_行(答えの頭, 問いの鍵="Q1", 回答="別の原文", 答えの原本へのリンク="作り物の原本/1"))
    n, out, err = _回す(d, r, capsys=capsys)
    assert n == 3 and any("割れる" in x for x in out["解けない"])


def test_片方だけ今の形なら止める(capsys):
    d, r = _前の形の事務所()
    t = d.物[_シート(d)]["タブ"]
    t["2_答え"] = [list(移.新しい答えの頭)]
    n, _, err = _回す(d, r, capsys=capsys)
    assert n == 2 and "片方だけ" in err


def test_先に質問と回答の移しが要る時は止める(capsys):
    d, r = _前の形の事務所(振り=[_振り("Q1", "x", "1", 反映先="聞き直し（お客さん待ち）")])
    n, _, err = _回す(d, r, capsys=capsys)
    assert n == 2 and "--部品 質問と回答" in err


def test_事務所待ちの行は移さず不備に出す(capsys):
    d, r = _前の形の事務所(振り=[*_前の形の振り(), _振り("Q1", "作り物の待ち", "1", 反映先="事務所待ち")])
    n, out, err = _回す(d, r, capsys=capsys)
    assert n == 0 and out["解けない"] == [], (err, out)
    assert out["移した後の数"][社]["行"] == 5 and out["移す前の数"][社]["行"] == 5   # 事務所待ちの 1 行を外し・Q4 の答えの 1 行を足す
    assert out["不備の数"][社]["事務所待ちの行"] == 1
