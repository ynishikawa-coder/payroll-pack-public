"""作り物の Drive の上で、道具/マスタの行を消す.py が、控えを 9_履歴 に置いて読み戻せた時だけマスタの要らない行を消し、
その項目を指す変更の記録（確かめ 空・仮）も一緒に消す＝消した後の段の解決と移しの点検に「今の項目に無い名」の仮が残らないこと。
控えを置けない・読み戻すと違う・読んだ後に行が変わった・印が違う時は何も消さない。値は全部作り物。"""
import importlib.util
import json
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

import drive口
from drive口.作り物 import 作り物のDrive
from 初期設定 import 型の口
import 作り物の顧客ID as 顧客  # noqa: E402

根 = Path(__file__).resolve().parents[2]


def _読む(名, path):
    s = importlib.util.spec_from_file_location(名, path)
    m = importlib.util.module_from_spec(s)
    s.loader.exec_module(m)
    return m


消 = _読む("マスタの行を消す", 根 / "道具" / "マスタの行を消す.py")
組 = _読む("移しの点検の試験_借り_消す", Path(__file__).resolve().parents[1] / "移し" / "test_作り物_移しの点検.py")
組.書けない作り物 = 作り物のDrive   # 消す試験は書ける作り物で組む
点 = 消.点
今 = datetime(2099, 3, 10, 9, 30, 0, tzinfo=ZoneInfo("Asia/Tokyo"))
月 = "2099.03支給（2月分）"
マ = 型の口.名("マスタ")
名 = "作り物の手当"
他社 = "作り物の他社"


def _タブ(d, タブ):
    本 = 型の口.タブの本(マ, タブ)
    s = next(i for i, x in d.物.items() if x["name"] == 本 and "タブ" in x)
    return d.物[s]["タブ"][型の口.タブの名(マ, タブ)]


def _足す(d, タブ, **x):
    g = _タブ(d, タブ)
    g.append([x.get(c, "") for c in g[0]])


def _列(d, タブ, 列):
    g = _タブ(d, タブ)
    i = g[0].index(列)
    return [r[i] if i < len(r) else "" for r in g[1:]]


def _事務所(変更=(), 人=(("1",), ("2",)), 項目を置く=True):
    d, r = 組._事務所(月の表=(月,), 変更=変更)
    if 項目を置く:
        _足す(d, "支給控除の項目", 顧客ID=顧客.自社, 項目=名, 支給か控除="支給")
        _足す(d, "支給控除の項目", 顧客ID=他社, 項目=名, 支給か控除="支給")
    _足す(d, "支給控除の項目", 顧客ID=顧客.自社, 項目="作り物の残る手当", 支給か控除="支給")
    for (i,) in 人:
        _足す(d, "人ごとの支給控除", 顧客ID=顧客.自社, 社員ID=i, 項目=名, 額="1000")
    return d, r


def _記(項目=名, 確かめ="", 会社=None, 社員ID="1"):
    return dict(顧客ID=会社 or 顧客.自社, 記録日="2099-01-01", 適用支給月="2099.01", 社員ID=社員ID,
                項目=項目, 新しい値="1000", 確かめ=確かめ)


def _写し(d):
    return json.dumps({i: {k: v for k, v in x.items() if k != "版"} for i, x in d.物.items()},
                      ensure_ascii=False, sort_keys=True, default=repr)


def _表(d):
    """シートの中身だけ（控えのフォルダの作りは見ない）。"""
    return json.dumps({i: x["タブ"] for i, x in d.物.items() if "タブ" in x}, ensure_ascii=False, sort_keys=True)


def _控え(d):
    return [x for x in d.物.values() if x["name"].startswith(消.控えの頭)]


def _回す(d, r, *a):
    return 消.main(["--根", r, "--会社", 顧客.自社, *a], 口=d, 今=今)


def _知らない名の記録(d, r):
    return [e for e in 点.点検(d, r).get(顧客.自社, {"誤り": []})["誤り"] if e["種"] == "知らない名の記録"]


def test_乾いた回しは何も書かず_数だけを出す(capsys):
    d, r = _事務所(変更=(_記(),), 人=())
    前 = _写し(d)
    assert _回す(d, r, "--タブ", "支給控除の項目", "--項目", 名) == 0
    assert _写し(d) == 前
    out = json.loads(capsys.readouterr().out)
    assert out["乾いた回し"] and out["消す数"] == {"支給控除の項目": 1, "変更の記録": 1}
    字 = json.dumps(out, ensure_ascii=False)
    assert "作り物-" not in 字 and "1000" not in 字   # id も行の中身も出さない


def test_項目を消すと_控えを置き_その項目を指す確かめていない記録も消す(capsys):
    """人ごとの支給控除に人の行が残る間は名は知っている名のまま＝まず人の行を消し、次に項目を消す。最後に記録が無くなる。"""
    d, r = _事務所(変更=(_記(), _記(確かめ="仮", 社員ID="2"), _記(確かめ="記録だけ"), _記(会社=他社),
                         _記(項目="作り物の残る手当")), 人=())
    assert _知らない名の記録(d, r) == []   # 消す前は知っている名
    assert _回す(d, r, "--タブ", "支給控除の項目", "--項目", 名) == 0
    計 = json.loads(capsys.readouterr().out)
    assert _回す(d, r, "--タブ", "支給控除の項目", "--項目", 名, "--当てる", "--印", 計["印"]) == 0
    out = json.loads(capsys.readouterr().out)
    assert out["当てた"]["消した"] == {"支給控除の項目": 1, "変更の記録": 2}
    assert [(c, x) for c, x in zip(_列(d, "支給控除の項目", "顧客ID"), _列(d, "支給控除の項目", "項目"))] == \
        [(他社, 名), (顧客.自社, "作り物の残る手当")]
    k = list(zip(_列(d, "変更の記録", "顧客ID"), _列(d, "変更の記録", "項目"), _列(d, "変更の記録", "確かめ")))
    assert k == [(顧客.自社, 名, "記録だけ"), (他社, 名, ""), (顧客.自社, "作り物の残る手当", "")]
    控え = _控え(d)
    assert len(控え) == 1 and 控え[0]["name"] == "マスタの行の控え_2099-03-10_093000.json"
    assert d.物[控え[0]["親"]]["name"] == 型の口.名("履歴") and d.物[控え[0]["親"]]["親"] == r
    中 = json.loads(控え[0]["中身"].decode("utf-8"))
    assert len(中["行"]) == 3 and all(x["読んだ行"] for x in 中["行"])
    assert _知らない名の記録(d, r) == []


def test_人の行だけを消して名が残る時は記録を消さない(capsys):
    d, r = _事務所(変更=(_記(),))
    前 = _列(d, "変更の記録", "項目")
    assert _回す(d, r, "--タブ", "人ごとの支給控除", "--項目", 名, "--社員ID", "1", "--当てる") == 0
    out = json.loads(capsys.readouterr().out)
    assert out["当てた"]["消した"] == {"人ごとの支給控除": 1}
    assert _列(d, "人ごとの支給控除", "社員ID") == ["2"]
    assert _列(d, "変更の記録", "項目") == 前


def test_人の行が最後の1つなら名が消える_記録も消す(capsys):
    d, r = _事務所(変更=(_記(),), 人=(("1",),), 項目を置く=False)
    assert _回す(d, r, "--タブ", "人ごとの支給控除", "--項目", 名, "--当てる") == 0
    out = json.loads(capsys.readouterr().out)
    assert out["当てた"]["消した"] == {"人ごとの支給控除": 1, "変更の記録": 1}
    assert _列(d, "人ごとの支給控除", "社員ID") == [] and _列(d, "変更の記録", "項目") == []
    assert _知らない名の記録(d, r) == []


def test_控えを置けなければ何も消さない(capsys):
    class 置けない(作り物のDrive):
        def ファイルを置く(self, *a, **k):
            raise RuntimeError("作り物の置けない")
    組.書けない作り物 = 置けない
    try:
        d, r = _事務所(変更=(_記(),), 人=())
    finally:
        組.書けない作り物 = 作り物のDrive
    前 = _表(d)
    assert _回す(d, r, "--タブ", "支給控除の項目", "--項目", 名, "--当てる") == 3
    assert "控えを 9_履歴 に置けない" in capsys.readouterr().err
    assert _表(d) == 前 and _控え(d) == []


def test_控えを読み戻すと違えば何も消さない(capsys):
    class 違う(作り物のDrive):
        def ファイルを読む(self, i):
            return super().ファイルを読む(i) + b" "
    組.書けない作り物 = 違う
    try:
        d, r = _事務所(変更=(_記(),), 人=())
    finally:
        組.書けない作り物 = 作り物のDrive
    assert _回す(d, r, "--タブ", "支給控除の項目", "--項目", 名, "--当てる") == 3
    assert "読み戻すと置いた字と違う" in capsys.readouterr().err
    assert 名 in _列(d, "支給控除の項目", "項目") and _列(d, "変更の記録", "項目") == [名]


def test_読んだ後に行が変われば何も消さない():
    d, r = _事務所(変更=(_記(),), 人=())
    計画 = 消.計画を組む(d, r, 顧客.自社, "支給控除の項目", 名)
    _タブ(d, "変更の記録")[1][型の口.Driveの見出し(マ, "変更の記録").index("新しい値")] = "2000"
    前 = _写し(d)
    try:
        消.当てる(消.消しを開けた口(d), r, 計画, 今=今)
    except 消.止める as e:
        assert "変わった行" in str(e)
    else:
        raise AssertionError("止まらなかった")
    assert _写し(d) == 前 and _控え(d) == []


def test_印が違えば止める(capsys):
    d, r = _事務所(変更=(_記(),), 人=())
    前 = _写し(d)
    assert _回す(d, r, "--タブ", "支給控除の項目", "--項目", 名, "--当てる", "--印", "0" * 16) == 3
    assert _写し(d) == 前


def test_社員IDで絞れるのは人ごとの支給控除だけ(capsys):
    d, r = _事務所()
    assert _回す(d, r, "--タブ", "支給控除の項目", "--項目", 名, "--社員ID", "1") == 2
    assert "人ごとの支給控除 だけ" in capsys.readouterr().err


def test_消しの口はこの命令の名で開き_行を消すだけを開ける():
    assert drive口.消してよい命令["道具/マスタの行を消す.py"] == frozenset({"行を消す"})


def _n回目で落ちる(n):
    class 落ちる(作り物のDrive):
        数 = 0

        def _行を消す(self, *a, **k):
            type(self).数 += 1
            if type(self).数 == n:
                raise RuntimeError("作り物の落ちる")
            return super()._行を消す(*a, **k)
    return 落ちる


def test_消す途中で止まっても_回し直すと知らない名の記録が残らない(capsys):
    """消す順は本の id に頼らない: どの回目で落ちても、回し直しで項目と記録が片付き、仮が残らない。"""
    for n in (1, 2, 3):
        組.書けない作り物 = _n回目で落ちる(n)
        try:
            d, r = _事務所(変更=(_記(), _記(確かめ="仮", 社員ID="2")), 人=())
        finally:
            組.書けない作り物 = 作り物のDrive
        assert _回す(d, r, "--タブ", "支給控除の項目", "--項目", 名, "--当てる") == 3, n
        assert "消す途中で止まった" in capsys.readouterr().err
        type(d).数 = -10 ** 6   # 回し直しでは落ちない
        assert _回す(d, r, "--タブ", "支給控除の項目", "--項目", 名, "--当てる") == 0, n
        capsys.readouterr()
        assert (顧客.自社, 名) not in list(zip(_列(d, "支給控除の項目", "顧客ID"), _列(d, "支給控除の項目", "項目"))), n
        assert _知らない名の記録(d, r) == [], n


def test_マスタの行が先に消えていても_回し直すとその項目を指す記録を消す(capsys):
    """前の版の順・手で消した等で項目の行だけが先に無い時も、名指しの項目を指す記録（今は知らない名）を片付ける。"""
    d, r = _事務所(変更=(_記(), _記(確かめ="確認済"), _記(項目="作り物の別の名")), 人=())
    g = _タブ(d, "支給控除の項目")
    i顧, i項 = g[0].index("顧客ID"), g[0].index("項目")
    g[:] = [x for x in g if not (x[i顧] == 顧客.自社 and x[i項] == 名)]
    assert [(e["件数"], e["訳"]) for e in _知らない名の記録(d, r)] == [(2, [名, "作り物の別の名"])]
    assert _回す(d, r, "--タブ", "支給控除の項目", "--項目", 名) == 0
    assert json.loads(capsys.readouterr().out)["消す数"] == {"変更の記録": 1}
    assert _回す(d, r, "--タブ", "支給控除の項目", "--項目", 名, "--当てる") == 0
    capsys.readouterr()
    k = list(zip(_列(d, "変更の記録", "項目"), _列(d, "変更の記録", "確かめ")))
    assert k == [(名, "確認済"), ("作り物の別の名", "")]   # 名指しでない名は消さない
    assert [(e["件数"], e["訳"]) for e in _知らない名の記録(d, r)] == [(1, ["作り物の別の名"])]
