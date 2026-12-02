"""作り物の Drive の上で、道具/移し/質問と回答.py が前の版の 質問と回答（1_問い に 宛先 の列・反映先 お客さん待ち・0_一覧 が無い）を
今の型へ直すこと（乾いた回しは書かない・印が違えば書かない・控えと記録を置く・2 度目は何もしない）。値は全部作り物。"""
import importlib.util
import json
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
組 = _読む("移しの点検の試験_借り_質問と回答", Path(__file__).resolve().parents[1] / "移し" / "test_作り物_移しの点検.py")
組.書けない作り物 = 作り物のDrive
今 = datetime(2099, 3, 10, 9, 30, 0, tzinfo=ZoneInfo("Asia/Tokyo"))
前の待ち = "聞き直し（お客さん待ち）"


def _問い(鍵, 状態=qa.聞いている, リンク=""):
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
    return 移.main(["--根", r, *a], 口=d, 今=今)


def _出た(capsys):
    return json.loads(capsys.readouterr().out)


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


def test_一覧の式は9列の名と式の道具を持ち_宛先を持たない():
    一覧 = next(x for x in 型の口.シートの型("質問と回答")["タブ"] if x.get("形") == "見る")
    assert 一覧["名"] == "0_一覧" and 一覧["式"].startswith("=")
    assert 一覧["見せる列"] == ["問いの鍵", "顧客ID", "聞いた支給月", "状態", "問いの文", "答え", "振り分け", "反映済みの数", "確認ページへのリンク"]
    for x in [*一覧["見せる列"], "LET", "XMATCH", "BYROW", "FILTER", "TEXTJOIN", "SORT"]:
        assert x in 一覧["式"], x
    assert "宛先" not in 一覧["式"]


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
    for m in ("表へ書く", "表へ足す", "タブを足す", "行を消す", "式を書く", "格子を広げる"):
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
