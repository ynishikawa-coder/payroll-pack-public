"""作り物の Drive の上で、道具/古い問いの文を直す.py が問いの文の URL だけを外し（乾いた回しは書かない・印が違えば書かない・
2 度目は何もしない）、文のほかの所や手で組んだ書き換えは 書く手順を当てる の照らしで通さないこと。値は全部作り物。"""
import importlib.util
import json
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

from drive口.作り物 import 作り物のDrive
from 初期設定 import 型の口
from 初期設定 import 質問と回答 as qa
from 月次 import 書く手順を当てる
import 作り物の顧客ID as 顧客  # noqa: E402

根 = Path(__file__).resolve().parents[2]


def _読む(名, path):
    s = importlib.util.spec_from_file_location(名, path)
    m = importlib.util.module_from_spec(s)
    s.loader.exec_module(m)
    return m


直 = _読む("古い問いの文を直す", 根 / "道具" / "古い問いの文を直す.py")
組 = _読む("移しの点検の試験_借り_文", Path(__file__).resolve().parents[1] / "移し" / "test_作り物_移しの点検.py")
組.書けない作り物 = 作り物のDrive
今 = datetime(2099, 3, 10, 9, 30, 0, tzinfo=ZoneInfo("Asia/Tokyo"))
リ = "確認ページへのリンク"
URL = "https://作り物.example/資料"


def _問い(鍵, 文, 状態=qa.聞いている, リンク=""):
    return dict(問いの鍵=鍵, 顧客ID=顧客.自社, 聞いた支給月="2099-02", 聞いた日="2099-02-03", 問いの文=文,
                確認ページへのリンク=リンク, 状態=状態)


def _組む():
    return 組._事務所(問い=[
        _問い("Q1", f"資料: {URL} の通りでよいか"),                       # リンクが空＝外した URL をリンクへ
        _問い("Q2", f"作り物の問い（資料: {URL}）", 状態=qa.答えた, リンク="確認/作り物.html"),   # リンクは在るまま
        _問い("Q3", "URL の無い作り物の問い"),                               # 触らない
        _問い("Q4", f"資料: {URL}", 状態=qa.取り下げ),                      # 取り下げは触らない
        _問い("Q5", URL),                                                  # 外すと空＝直せない
    ])


def _問いの格子(d):
    k = next(i for i, x in d.物.items() if x["name"] == qa.ファイル() and "タブ" in x)
    return d.物[k]["タブ"][qa.Driveのタブ("問い")]


def _写し(d):
    return json.dumps({i: {k: v for k, v in x.items() if k != "版"} for i, x in d.物.items()},
                      ensure_ascii=False, sort_keys=True, default=repr)


def _行(d, 鍵):
    g = _問いの格子(d)
    return dict(zip(g[0], next(r for r in g[1:] if r[0] == 鍵)))


def _回す(d, r, *a):
    return 直.main(["--根", r, *a], 口=d, 今=今)


def _記録(d):
    return [x for x in d.物.values() if x["name"].startswith(直.記録の頭)]


def test_乾いた回しは何も書かず_数と直せない鍵だけ出す(capsys):
    d, r = _組む()
    前 = _写し(d)
    assert _回す(d, r) == 0
    assert _写し(d) == 前
    out = json.loads(capsys.readouterr().out)
    assert out["乾いた回し"] and out["直す問いの数"] == {顧客.自社: 2}
    assert [x["問いの鍵"] for x in out["直せない"]] == ["Q5"]
    字 = json.dumps(out, ensure_ascii=False)
    assert "作り物-" not in 字 and URL not in 字 and "作り物の問い" not in 字   # id・URL・文を出さない


def test_印が無いか違えば書かない(capsys):
    d, r = _組む()
    前 = _写し(d)
    assert _回す(d, r, "--当てる") == 3
    assert _回す(d, r, "--当てる", "--印", "0" * 16) == 3
    assert _写し(d) == 前 and not _記録(d)


def test_当てると文から_URL_を外し_2度目は何もしない(capsys):
    d, r = _組む()
    assert _回す(d, r) == 0
    印 = json.loads(capsys.readouterr().out)["印"]
    assert _回す(d, r, "--当てる", "--印", 印) == 0
    q1, q2, q3, q4 = (_行(d, k) for k in ("Q1", "Q2", "Q3", "Q4"))
    assert q1["問いの文"] == "資料の通りでよいか" and q1[リ] == URL
    assert q2["問いの文"] == "作り物の問い" and q2[リ] == "確認/作り物.html"
    assert q2["状態"] == qa.答えた and q3["問いの文"] == "URL の無い作り物の問い" and URL in q4["問いの文"]
    assert len(_記録(d)) == 1
    記録 = json.loads(_記録(d)[0]["中身"])
    assert 記録["直した問いの数"] == {顧客.自社: 2} and URL not in json.dumps(記録, ensure_ascii=False)
    assert 記録["直せない問いの数"] == 1   # 外すと空の Q5 は直せない＝数を記録に残す
    capsys.readouterr()
    前 = _写し(d)
    assert _回す(d, r) == 0
    out = json.loads(capsys.readouterr().out)
    assert out["直す問いの数"] == {} and [x["問いの鍵"] for x in out["直せない"]] == ["Q5"]
    assert _回す(d, r, "--当てる", "--印", out["印"]) == 0
    assert _写し(d) == 前


def test_手で組んだ文の書き換えは照らしで通さない():
    """証の無い・正本と違う文の 値を書く は 書く手順を当てる が止める（この道具の手順だけが文を書き換えられる）。"""
    d, r = _組む()
    案 = 直.案を組む(d, r)
    x = next(x for x in 案["手順"] if x["範囲"].startswith(qa.列の字(qa.見出し("問い").index("問いの文") + 1)))
    for 手 in (dict(x, 証=[]), dict(x, 値=[["作り物の別の文", *x["値"][0][1:]]])):
        前 = _写し(d)
        code, _ = 書く手順を当てる.当てる(d, 案["物"], {"手順": [手]})
        assert code != 0 and _写し(d) == 前


def test_事務所に質問と回答が無ければ読めないで止める(capsys):
    d, r = _組む()
    k = next(i for i, x in d.物.items() if x["name"] == qa.ファイル() and "タブ" in x)
    d.物[k]["name"] = "作り物の別の名"
    assert _回す(d, r) == 2
    assert "作り物-" not in capsys.readouterr().err


def _最初の表の書きで落とす(d, 頭):
    """最初の表の書きの時に 9_履歴 の記録（頭で引く）を写して落とす作り物 → 写しの dict（"記録": [記録の中身]）。"""
    見た = {}
    for m in ("表へ書く", "表へ足す", "タブを足す", "行を消す", "式を書く", "格子を広げる"):
        def 落ちる(*a, **k):
            見た.setdefault("記録", [json.loads(x["中身"]) for x in d.物.values() if x["name"].startswith(頭)])
            raise RuntimeError("作り物の落ち")
        setattr(d, m, 落ちる)
    return 見た


def _記録たち(d, 頭):
    return [json.loads(x["中身"]) for x in d.物.values() if x["name"].startswith(頭)]


def test_最初の書きの前に当て中の記録が在り_落ちたら同じ記録を止まったにする(capsys):
    d, r = _組む()
    assert _回す(d, r) == 0
    印 = json.loads(capsys.readouterr().out)["印"]
    見た = _最初の表の書きで落とす(d, 直.記録の頭)
    try:
        rc = _回す(d, r, "--当てる", "--印", 印)
    except RuntimeError:
        rc = None
    assert rc != 0
    assert len(見た["記録"]) == 1 and 見た["記録"][0]["状態"].startswith("当て中")
    後 = _記録たち(d, 直.記録の頭)
    assert len(後) == 1 and 後[0]["状態"] == "止まった"
