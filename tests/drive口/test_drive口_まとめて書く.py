"""Drive口 のまとめ書き（表へまとめて書く）・まとめ消し（行をまとめて消す）・読み書きで分けた 1 分の枠・読みの控え・
記録の書き出しを終わりの 1 回にまとめる事の試験。作り物の口（drive口.作り物）と、Google の口に作り物の Sheets を渡した物で照らす。
本番の Drive・Google には打たない（作り物の頼みだけ）。"""
import copy

import pytest

import drive口
from drive口 import _google
from drive口.作り物 import 作り物のDrive


# ── 作り物の Sheets（Google の口へ渡す）: 範囲の字ごとに値を持ち、打った頼みを並べる ────────────────

class _頼み:
    def __init__(self, 帳, 名, method, 返す):
        self.帳, self.名, self.method, self._返す = 帳, 名, method, 返す
        self.uri = "https://sheets.googleapis.com/v4/spreadsheets/作り物のシート/x"

    def execute(self):
        self.帳.append(self.名)
        return self._返す()


class _値の口:
    def __init__(self, 親):
        self.親 = 親

    def batchGet(self, *, spreadsheetId, ranges, **kw):
        p = self.親
        return _頼み(p.帳, "batchGet", "GET",
                   lambda: {"valueRanges": [{"values": copy.deepcopy(p.値.get(r, []))} for r in ranges]})

    def get(self, *, spreadsheetId, range, **kw):
        p = self.親
        return _頼み(p.帳, "get", "GET", lambda: {"values": copy.deepcopy(p.値.get(range, []))})

    def update(self, *, spreadsheetId, range, valueInputOption, body):
        p = self.親
        def 書く():
            p.値[range] = copy.deepcopy(body["values"])
            return {}
        return _頼み(p.帳, "update", "PUT", 書く)

    def batchUpdate(self, *, spreadsheetId, body):
        p = self.親
        def 書く():
            p.書いた体.append(copy.deepcopy(body))
            if not p.書いても当たらない:
                for x in body["data"]:
                    p.値[x["range"]] = copy.deepcopy(x["values"])
            return {}
        return _頼み(p.帳, "values.batchUpdate", "POST", 書く)


class _作り物のSheets:
    def __init__(self, 値=None, タブ=("タブ",)):
        self.値 = dict(値 or {})
        self.タブ = list(タブ)
        self.帳: list[str] = []
        self.書いた体: list[dict] = []
        self.消した体: list[dict] = []
        self.書いても当たらない = False

    def spreadsheets(self):
        return self

    def values(self):
        return _値の口(self)

    def get(self, *, spreadsheetId, fields, **kw):
        return _頼み(self.帳, "spreadsheets.get", "GET",
                   lambda: {"sheets": [{"properties": {"sheetId": i + 7, "title": t}} for i, t in enumerate(self.タブ)]})

    def batchUpdate(self, *, spreadsheetId, body):
        def 書く():
            self.消した体.append(copy.deepcopy(body))
            return {}
        return _頼み(self.帳, "spreadsheets.batchUpdate", "POST", 書く)


def _Googleの口(s, 枠=None):
    return _google.Googleの口(None, s, 枠=枠 or _google._読み書きの枠(50, 時計=lambda: 0.0, 眠る=lambda x: None))


def _作り物の表(行の数=5):
    d = 作り物のDrive()
    s = d.シートを作る(d.根を作る(), "作り物の表", ["タブ"])
    d.表へ書く(s, drive口.範囲("タブ", "A1"), [[f"行{i}", "0"] for i in range(1, 行の数 + 1)])
    d.呼びを数え直す()
    return d, s


def _範囲(i):
    return drive口.範囲("タブ", f"B{i}")


# ── 1. 呼びの数が減る（前→後）・振る舞いは同じ ─────────────────────────────────────

def test_まとめ書きは1回の呼びで_1つずつ書くのと同じ表になる():
    """前: 表へ書く を 5 回（Google へ 5 つの頼み）。後: 表へまとめて書く 1 回（前の値の照らし・書き・読み直しの 3 つの頼み）。"""
    書く = [(_範囲(i), [[str(i * 10)]]) for i in range(1, 6)]
    前_d, 前_s = _作り物の表()
    for r, v in 書く:
        前_d.表へ書く(前_s, r, v)
    後_d, 後_s = _作り物の表()
    後_d.表へまとめて書く(後_s, 書く, 前の値=[[["0"]]] * 5)
    assert 前_d.呼びの数() == {"表へ書く": 5}
    assert 後_d.呼びの数() == {"表へまとめて書く": 1, "表へまとめて書く の塊": 1}
    全部 = drive口.範囲("タブ")
    assert 前_d.表を読む(前_s, 全部) == 後_d.表を読む(後_s, 全部) == [[f"行{i}", str(i * 10)] for i in range(1, 6)]

    s = _作り物のSheets({r: [["0"]] for r, _ in 書く})
    _Googleの口(s).表へまとめて書く("作り物のシート", 書く, 前の値=[[["0"]]] * 5)
    assert s.帳 == ["batchGet", "values.batchUpdate", "batchGet"]
    assert s.書いた体 == [{"valueInputOption": "RAW", "data": [{"range": r, "values": v} for r, v in 書く]}]
    assert {r: s.値[r] for r, _ in 書く} == dict(書く)


def test_前の値が今と違えば何も書かない():
    書く = [(_範囲(1), [["10"]]), (_範囲(2), [["20"]])]
    d, s = _作り物の表()
    d.表へ書く(s, _範囲(2), [["人の手"]])
    前 = copy.deepcopy(d.物)
    with pytest.raises(drive口.版が違う):
        d.表へまとめて書く(s, 書く, 前の値=[[["0"]], [["0"]]])
    assert d.物 == 前

    g = _作り物のSheets({_範囲(1): [["0"]], _範囲(2): [["人の手"]]})
    with pytest.raises(drive口.版が違う):
        _Googleの口(g).表へまとめて書く("作り物のシート", 書く, 前の値=[[["0"]], [["0"]]])
    assert g.帳 == ["batchGet"] and g.書いた体 == []


def test_読み直しが書いた値と違えば止まる():
    g = _作り物のSheets({_範囲(1): [["0"]]})
    g.書いても当たらない = True
    with pytest.raises(drive口.読み直しが違う):
        _Googleの口(g).表へまとめて書く("作り物のシート", [(_範囲(1), [["10"]])])
    assert g.帳 == ["values.batchUpdate", "batchGet"]


def test_頼みの上限で塊に割り_2つ目の塊で止まれば途中まで書いたで済んだ所を言う(monkeypatch):
    """1 つの頼みの上限（2MB）を超える物は塊に割る。塊ごとに全部当たるか何も当たらない。2 つ目から止まれば 途中まで書いた。"""
    書く = [(_範囲(i), [["x" * 40]]) for i in range(1, 5)]
    一つ = drive口.塊に割る(書く[:1], 上限=10_000)
    assert 一つ == [(0, 1)]
    monkeypatch.setattr(drive口, "頼みの上限", 200)
    塊 = drive口.塊に割る(書く)
    assert len(塊) >= 2 and 塊[0][0] == 0 and 塊[-1][1] == 4
    assert all(a[1] == b[0] for a, b in zip(塊, 塊[1:]))
    with pytest.raises(ValueError, match="上限"):
        drive口.塊に割る([(_範囲(1), [["x" * 400]])])

    d, s = _作り物の表()
    d.表へ書く(s, _範囲(4), [["人の手"]])
    d.呼びを数え直す()
    with pytest.raises(drive口.途中まで書いた) as e:
        d.表へまとめて書く(s, 書く, 前の値=[[["0"]]] * 4)
    済んだ = e.value.済んだ書く数
    assert e.value.済んだ数 >= 1 and e.value.塊の数 == len(塊) and 0 < 済んだ < 4
    assert "打ち直す" in str(e.value) and isinstance(e.value.__cause__, drive口.版が違う)
    表 = d.表を読む(s, drive口.範囲("タブ"))
    assert [r[1] for r in 表[:済んだ]] == ["x" * 40] * 済んだ   # 済んだ塊は書けた
    assert 表[3][1] == "人の手"                                   # 止まった塊は何も書かない

    g = _作り物のSheets({r: [["0"]] for r, _ in 書く})
    _Googleの口(g).表へまとめて書く("作り物のシート", 書く)
    assert len(g.書いた体) == len(塊) and g.帳.count("values.batchUpdate") == len(塊)


# ── 2. 読みと書きで分けた 1 分の枠・Drive v3 も数える ───────────────────────────────

def test_読みと書きは別に枠を数える():
    眠り = []
    枠 = _google._読み書きの枠(2, 時計=lambda: 0.0, 眠る=眠り.append)
    g = _作り物のSheets({_範囲(1): [["0"]]})
    口 = _Googleの口(g, 枠)
    口.表を読む("作り物のシート", _範囲(1))
    口.表を読む("作り物のシート", _範囲(2))
    口.表へ書く("作り物のシート", _範囲(1), [["1"]])
    口.表へ書く("作り物のシート", _範囲(2), [["2"]])
    assert 眠り == []                      # 読み 2・書き 2 は、それぞれの枠の内
    口.表へ書く("作り物のシート", _範囲(3), [["3"]])
    assert len(眠り) == 1                  # 書きの 3 つ目で書きの枠だけが尽きる
    assert len(枠.読む._打った) == 2 and len(枠.書く._打った) >= 3


def test_読み書きの見分けは頼みのmethodで決める():
    class 頼(object):
        def __init__(self, m):
            self.method = m
    assert not _google._書く頼みか(頼("GET")) and _google._書く頼みか(頼("POST")) and _google._書く頼みか(頼("put"))
    assert not _google._書く頼みか(object())
    r = 頼("GET")
    r.uri = "https://sheets.googleapis.com/v4/spreadsheets/abc/values/x"
    assert _google._頼みのシートid(r) == "abc" and _google._頼みのシートid(頼("GET")) is None


# ── 3. 読みの控え ─────────────────────────────────────────────────────────────

def test_控えは既定で閉じ_照らしの読みは外の書き込みを見る():
    # 前: 読みの控えが口の中にずっと残り、書く直前の照らしの読みが古い値を返して、別の窓・人が先に書いた物を書き潰した
    # 後: 控えは既定で閉じる。読むたびに今の値を打つ
    g = _作り物のSheets({_範囲(1): [["0"]]})
    口 = _Googleの口(g)
    assert 口.表を読む("作り物のシート", _範囲(1)) == [["0"]]
    g.値[_範囲(1)] = [["人の手"]]   # 外（別の窓・人）が書いた
    assert 口.表を読む("作り物のシート", _範囲(1)) == [["人の手"]]
    assert 口.表をまとめて読む("作り物のシート", [_範囲(1)]) == [[["人の手"]]]
    assert g.帳 == ["get", "get", "batchGet"]


def test_控えて読むの中だけ同じ範囲を2度読まず_書いたら捨て_出たら全部捨てる():
    g = _作り物のSheets({_範囲(1): [["0"]], _範囲(2): [["0"]]})
    口 = _Googleの口(g)
    with 口._控えて読む():
        assert 口.表を読む("作り物のシート", _範囲(1)) == [["0"]]
        assert 口.表を読む("作り物のシート", _範囲(1)) == [["0"]]
        assert 口.表をまとめて読む("作り物のシート", [_範囲(1), _範囲(2)]) == [[["0"]], [["0"]]]
        assert g.帳 == ["get", "batchGet"]   # 読み残しの 範囲(2) だけを打つ
        g.帳.clear()
        口.表へまとめて書く("作り物のシート", [(_範囲(1), [["9"]])], 前の値=[[["0"]]])   # 前の値の照らし・読み直しは控えを通らない
        assert g.帳 == ["batchGet", "values.batchUpdate", "batchGet"]
        g.帳.clear()
        assert 口.表を読む("作り物のシート", _範囲(1)) == [["9"]]   # 書いたシートの控えは捨てた
        assert g.帳 == ["get"]
    g.帳.clear()
    g.値[_範囲(1)] = [["人の手"]]
    assert 口.表を読む("作り物のシート", _範囲(1)) == [["人の手"]]   # 出たら控えは無い
    assert g.帳 == ["get"]


# ── 4. まとめ消し: 既定で閉じる・開けた口だけが 1 回で消す ─────────────────────────────

def test_まとめ消しは既定で閉じ_行を消すの開けだけが照らしてから後ろの行から消す():
    d, s = _作り物の表()
    前 = copy.deepcopy(d.物)
    with pytest.raises(drive口.消せない):
        d.行をまとめて消す(s, "タブ", [(2, ["行2", "0"])])
    with pytest.raises(drive口.消せない):
        drive口.記録する口(d, "道具/作り物.py").行をまとめて消す(s, "タブ", [(2, ["行2", "0"])])
    assert d.物 == 前
    開 = drive口.消しを開く(d, "道具/移しを当てる.py")
    with pytest.raises(drive口.版が違う):           # 1 行でも違えば、どの行も消さない
        開.行をまとめて消す(s, "タブ", [(2, ["行2", "0"]), (4, ["違う", "0"])])
    assert d.物 == 前
    with pytest.raises(ValueError):
        開.行をまとめて消す(s, "タブ", [(2, ["行2", "0"]), (2, ["行2", "0"])])
    d.呼びを数え直す()
    開.行をまとめて消す(s, "タブ", [(2, ["行2", "0"]), (4, ["行4", "0"])])
    assert d.呼びの数() == {"_行をまとめて消す": 1}
    assert d.表を読む(s, drive口.範囲("タブ")) == [["行1", "0"], ["行3", "0"], ["行5", "0"]]

    g = _作り物のSheets({drive口.範囲("タブ", f"{n}:{n}"): [[f"行{n}", "0"]] for n in range(1, 6)})
    with pytest.raises(drive口.消せない):
        _Googleの口(g).行をまとめて消す("作り物のシート", "タブ", [(2, ["行2", "0"])])
    assert g.帳 == []
    drive口.消しを開く(_Googleの口(g), "道具/移しを当てる.py").行をまとめて消す(
        "作り物のシート", "タブ", [(2, ["行2", "0"]), (4, ["行4", "0"])])
    assert g.帳 == ["batchGet", "spreadsheets.get", "spreadsheets.batchUpdate"]
    assert [x["deleteDimension"]["range"]["startIndex"] for x in g.消した体[0]["requests"]] == [3, 1]
    g.帳.clear()
    with pytest.raises(drive口.版が違う):
        drive口.消しを開く(_Googleの口(g), "道具/移しを当てる.py").行をまとめて消す(
            "作り物のシート", "タブ", [(5, ["違う", "0"])])
    assert g.帳 == ["batchGet"] and len(g.消した体) == 1


# ── 5. 記録は終わりの 1 回だけ書き出す ───────────────────────────────────────────

def test_記録は途中で書き出さず_終わりの1回で足して読み直す():
    d = 作り物のDrive()
    根 = d.根を作る()
    s = d.シートを作る(根, "作り物の表", ["タブ"])
    口 = drive口.記録する口(d, "道具/作り物.py")
    口.根を決める(根)
    d.呼びを数え直す()
    for i in range(1, 61):
        口.表へ書く(s, _範囲(i), [[str(i)]])
    口.表へまとめて書く(s, [(_範囲(61), [["61"]])])
    assert d.呼びの数() == {"表へ書く": 60, "表へまとめて書く": 1, "表へまとめて書く の塊": 1}   # 途中で記録へ書かない
    assert 口.待ちの数() == 61
    口.書き出す()
    数 = d.呼びの数()
    assert 数["表へ足す"] == 1 and 数["表を読む"] == 1 and 口.待ちの数() == 0
    行たち = [r for i, x in d.物.items() if x.get("タブ", {}).get(drive口.書いた記録のタブ) is not None
            for r in d.表を読む(i, drive口.範囲(drive口.書いた記録のタブ))[1:]]
    assert len(行たち) == 61 and 行たち[-1][5] == "表へまとめて書く" and "範囲たち" in 行たち[-1][7]
    assert "61" not in 行たち[-1][7].replace(_範囲(61), "")   # 値は記録に書かない（範囲の字だけ）


def test_書き出しの読み直しで見えなければ待ちを残して止める(monkeypatch):
    d = 作り物のDrive()
    根 = d.根を作る()
    s = d.シートを作る(根, "作り物の表", ["タブ"])
    口 = drive口.記録する口(d, "道具/作り物.py")
    口.根を決める(根)
    口.表へ書く(s, _範囲(1), [["1"]])
    monkeypatch.setattr(d, "表へ足す", lambda *a, **k: None)   # 足したつもりで当たらない
    with pytest.raises(drive口.読み直しが違う):
        口.書き出す()
    assert 口.待ちの数() == 1
