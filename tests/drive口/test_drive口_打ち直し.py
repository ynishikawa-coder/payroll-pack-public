"""drive口/_google.py の _実行: 429（打ちすぎ）・5xx は待って打ち直し、上限で頭打ち・1 分の枠が戻った後の 1 回で止まる。ほかの赤はすぐ上げる。
本物の Google には触らない（頼みの作り物で照らす）。"""
import ssl
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from drive口 import _google  # noqa: E402


class _赤(Exception):
    def __init__(self, 状態):
        super().__init__(f"作り物の赤 {状態}")
        self.resp = SimpleNamespace(status=状態)


class _頼み:
    def __init__(self, 赤たち, 値="済"):
        self.赤たち, self.値, self.打った = list(赤たち), 値, 0

    def execute(self):
        self.打った += 1
        if self.赤たち:
            raise self.赤たち.pop(0)
        return self.値


def test_429は待って打ち直し_通れば値を返す():
    眠り = []
    r = _頼み([_赤(429), _赤(429), _赤(503)])
    assert _google._実行(r, 眠る=眠り.append, 乱=lambda: 0.5) == "済"
    assert r.打った == 4 and 眠り == [1, 2, 4]


def test_429が続けば倍に延ばし_枠の残りを待った後の1回で上限の赤で止める():
    """読む頼み: 尽きたら drive口.上限（訳に「上限」・元の赤でない）。倍の待ちが枠の残りを越えたら、残りを待つ。"""
    import drive口
    眠り = []
    r = _頼み([_赤(429)] * 20)
    with pytest.raises(drive口.上限, match="上限"):
        _google._実行(r, 眠る=眠り.append, 乱=lambda: 0.5)
    assert 眠り == [1, 2, 4, 8, 16, 29 + 0.5]   # 31 秒待った後の 32 は残り 29 を越える＝残り＋ゆらぎ
    assert r.打った == 7
    assert max(眠り) <= _google._待つ上限
    assert issubclass(drive口.上限, Exception)   # 書く流れの中の読みでも使う側の except Exception が知らせを残せる


def test_書く頼みで429が尽きたら上限で書けないで止める():
    """書く頼み: 尽きたら 上限で書けない（上限の子・訳に「上限」と「書けていない」）。"""
    import drive口
    r = _頼み([_赤(429)] * 10)
    with pytest.raises(drive口.上限で書けない, match="上限"):
        _google._実行(r, 眠る=lambda s: None, 書く=True, 乱=lambda: 0.5)
    assert r.打った == 7


def test_5xxが尽きたら元の赤を上げる_上限と言わない():
    r = _頼み([_赤(503)] * 10)
    with pytest.raises(_赤):
        _google._実行(r, 眠る=lambda s: None, 乱=lambda: 0.5)
    assert r.打った == 7


@pytest.mark.parametrize("状態", [403, 400])
def test_打ち直さない赤はすぐ上げる(状態):
    眠り = []
    r = _頼み([_赤(状態)])
    with pytest.raises(_赤):
        _google._実行(r, 眠る=眠り.append)
    assert r.打った == 1 and 眠り == []


def test_404はパックの見つからないで上げ_訳に元の赤の字を出さない():
    # 前: 注は「無い file は KeyError」・実の口は Google の 404 をそのまま上げた（作り物と実の口で型が違い、元の赤の字に id が混ざる）
    # 後: 実の口も作り物も drive口.見つからない（KeyError の子）で上げ、訳に id を入れない。打ち直さない
    import drive口

    class _idつきの赤(_赤):
        def __str__(self):
            return "https://www.googleapis.com/drive/v3/files/作り物の秘密のid"
    眠り = []
    r = _頼み([_idつきの赤(404)])
    with pytest.raises(drive口.見つからない) as e:
        _google._実行(r, 眠る=眠り.append)
    assert isinstance(e.value, KeyError) and "秘密" not in str(e.value) and "秘密" not in drive口.訳(e.value)
    assert r.打った == 1 and 眠り == [] and e.value.__cause__ is None


def test_訳はパックの赤だけ字を出し_ほかは型の名と状態だけ():
    import drive口

    class _idつきの赤(_赤):
        def __str__(self):
            return "作り物の秘密の url"
    assert drive口.訳(_idつきの赤(403)) == "_idつきの赤（状態 403）"
    assert drive口.訳(ValueError("作り物の秘密")) == "ValueError"
    assert drive口.訳(drive口.見つからない("無い訳")) == "見つからない: 無い訳"
    assert drive口.訳(RuntimeError("通す訳"), (RuntimeError,)) == "RuntimeError: 通す訳"
    # 部品が無い時は部品（module）の名だけを足す（何を入れれば直るか。字の中身は出さない）
    assert drive口.訳(ModuleNotFoundError("作り物の秘密", name="作り物の部品")) == "ModuleNotFoundError（部品 作り物の部品）"
    assert drive口.訳(ImportError("作り物の秘密")) == "ImportError"


def test_数えるは打ち直しも続きの打ちも1回と数え_口の打った数に積む():
    # 前: 道具が見込みの表（口ごとの頼みの数）で数え、続きの頁・429 の打ち直しを数えなかった
    # 後: _実行 が打つたびに数える＝Googleの口.打った数 が実の数（正本は _実行 の 1 か所）
    数 = []
    _google._実行(_頼み([_赤(429), _赤(503)]), 眠る=lambda s: None, 乱=lambda: 0.5, 数える=lambda: 数.append(1))
    assert len(数) == 3
    口 = _google.Googleの口(None, None, 枠=_google._分の枠(50, 時計=lambda: 0.0, 眠る=lambda s: None))
    assert 口.打った数 == 0
    口._表(_頼み([_赤(429)]), 眠る=lambda s: None, 乱=lambda: 0.5)
    口._打つ(_頼み([_赤(500), _赤(429)]), 眠る=lambda s: None, 乱=lambda: 0.5)
    with pytest.raises(_赤):
        口._打つ(_頼み([_赤(403)]), 眠る=lambda s: None)
    assert 口.打った数 == 2 + 3 + 1   # 赤で止まった打ちも Google へ打った 1 回


def test_状態の無い赤も打ち直さず上げる():
    r = _頼み([ValueError("作り物")])
    with pytest.raises(ValueError):
        _google._実行(r, 眠る=lambda s: None)
    assert r.打った == 1


@pytest.mark.parametrize("赤", [BrokenPipeError, ConnectionResetError, TimeoutError, ssl.SSLError, ssl.SSLEOFError])
def test_つながりが途中で切れた赤は5xxと同じに打ち直し_二つできる頼みは打ち直さない(赤):
    """長い命令（写しを作る）で使い回すつながりが切れても 1 回の切れで止まらない。届いたか分からないので二つできる頼みは上げる。
    切れるたびに頼みのつながりを閉じる（切れたつながりを次の打ちで使い回さない・二つできる頼みも閉じてから上げる）。"""
    眠り = []
    r = _頼み([赤("作り物"), 赤("作り物")])
    r.http = SimpleNamespace(閉じた=0)
    r.http.close = lambda: setattr(r.http, "閉じた", r.http.閉じた + 1)
    assert _google._実行(r, 眠る=眠り.append, 乱=lambda: 0.5) == "済"
    assert r.打った == 3 and 眠り == [1, 2] and r.http.閉じた == 2
    r = _頼み([赤("作り物")])
    r.http = SimpleNamespace(閉じた=0)
    r.http.close = lambda: setattr(r.http, "閉じた", r.http.閉じた + 1)
    with pytest.raises(赤):
        _google._実行(r, 眠る=lambda s: None, 二つできる=True)
    assert r.打った == 1 and r.http.閉じた == 1


def test_答えない時は待った秒も数え_残りを言って止める():
    """時間切れ（1 回 _呼びの秒）は答えを待った秒も枠の秒に数える＝何時間も打ち続けず、残りを言う TimeoutError で止める。"""
    今 = [0.0]

    class _答えない:
        打った = 0

        def execute(self):
            self.打った += 1
            今[0] += _google._呼びの秒
            raise TimeoutError("timed out")
    r = _答えない()
    with pytest.raises(TimeoutError, match="答えない.*残りから"):
        _google._実行(r, 眠る=lambda s: None, 乱=lambda: 0.5, 時計=lambda: 今[0])
    assert r.打った == 2   # 1 回目の時間切れで枠の秒（60）を使い切り、枠の後の 1 回で止まる


def test_つながりの切れが続けば枠の後の1回で元の赤を上げる():
    r = _頼み([BrokenPipeError("作り物")] * 20)
    with pytest.raises(BrokenPipeError):
        _google._実行(r, 眠る=lambda s: None, 乱=lambda: 0.5)
    assert r.打った == 7


@pytest.mark.parametrize("状態", [500, 502, 503, 504])
def test_二つできる頼みは5xxで打ち直さず_429だけ打ち直す(状態):
    """values.append・files.create は 2 回届けば 2 つできる＝5xx（書けたか分からない）では打ち直さず上げる。"""
    r = _頼み([_赤(状態)])
    with pytest.raises(_赤):
        _google._実行(r, 眠る=lambda s: None, 二つできる=True)
    assert r.打った == 1
    眠り = []
    r = _頼み([_赤(429), _赤(429)])
    assert _google._実行(r, 眠る=眠り.append, 二つできる=True, 乱=lambda: 0.5) == "済"
    assert r.打った == 3 and 眠り == [1, 2]


def test_表へ足すとファイルを作るは二つできる頼みとして打つ():
    """表へ足す（values.append）・ファイルを置く・シートを作る（files.create）・行を消す と 行をまとめて消す と 列を消す
    （deleteDimension）・ファイルを複製する（files.copy）が 二つできる で _実行 を呼ぶ（書き先で照らす）。"""
    import inspect
    字 = inspect.getsource(_google)
    assert 字.count("二つできる=True") == 7


@pytest.mark.parametrize("乱, 待ち", [(0.0, 0.5), (0.5, 1.0), (0.999, 1.499)])
def test_打ち直しの待ちはゆらぐ_同じ鍵の窓が同じ時に打ち直さない(乱, 待ち):
    """待ち＝基 ×（0.5＋乱）。並ぶ窓が同じ刻みで揃って 429 を食い合わない。"""
    眠り = []
    _google._実行(_頼み([_赤(429)]), 眠る=眠り.append, 乱=lambda: 乱)
    assert 眠り == [pytest.approx(待ち)]


def _尽きるまで(乱):
    import drive口
    眠り = []
    打ちの前の和 = []
    r = _頼み([_赤(429)] * 50)
    元 = r.execute

    def 打つ():
        打ちの前の和.append(sum(眠り))
        return 元()
    r.execute = 打つ
    with pytest.raises(drive口.上限):
        _google._実行(r, 眠る=眠り.append, 乱=乱)
    return 眠り, 打ちの前の和


@pytest.mark.parametrize("乱", [0.0, 1e-9, 0.5, 0.999999])
def test_最後の打ちは1分の枠が戻った後_枠が戻る前には止めない(乱):
    """約束「打ち直しを止めるのは 1 分の枠が戻った後の打ちも赤の時だけ」を乱の下の端・上の端で照らす。
    止める前の最後の打ちは待ちの和 60 秒以上、その前の打ちは全部 60 秒より前（枠が戻る前の打ちで止めない）。"""
    眠り, 前の和 = _尽きるまで(lambda: 乱)
    assert 前の和[-1] >= _google._枠の戻る秒
    assert all(t < _google._枠の戻る秒 for t in 前の和[:-1])
    assert 前の和[-1] < _google._枠の戻る秒 + 1   # 枠が戻った後は 1 秒の内に打つ（待ちすぎない）
    assert max(眠り) <= 1.5 * _google._待つ上限


def test_乱を一様に引いても_最後の打ちは枠が戻った後():
    """本物の random.random を多数回引き、どの引きでも止める前の打ちが枠の戻った後（下の端の写しの数え）。"""
    import random
    random.seed(20261129)
    for _ in range(2000):
        _, 前の和 = _尽きるまで(None)
        assert _google._枠の戻る秒 <= 前の和[-1] < _google._枠の戻る秒 + 1
        assert all(t < _google._枠の戻る秒 for t in 前の和[:-1])


class _時計:
    def __init__(self):
        self.今 = 0.0
        self.眠り = []

    def __call__(self):
        return self.今

    def 眠る(self, s):
        self.眠り.append(s)
        self.今 += s


@pytest.mark.parametrize("数, 打つ, 眠りの数", [(3, 3, 0), (3, 4, 1), (3, 7, 2), (50, 50, 0), (50, 51, 1)])
def test_1分の枠を越える打ちは打つ前に待つ(数, 打つ, 眠りの数):
    """Sheets の 1 分の枠（読み・書き）を越えて打たない＝429 を待つ前に自分で待つ。"""
    時 = _時計()
    枠 = _google._分の枠(数, 時計=時, 眠る=時.眠る)
    for _ in range(打つ):
        枠.待つ()
    assert len(時.眠り) == 眠りの数
    assert all(s > 0 for s in 時.眠り)


def test_枠は_実行の打ちごとに数える_打ち直しも数える():
    時 = _時計()
    枠 = _google._分の枠(2, 時計=時, 眠る=時.眠る)
    _google._実行(_頼み([_赤(429)]), 眠る=lambda s: None, 枠=枠, 乱=lambda: 0.5)
    assert len(枠._打った) == 2
    _google._実行(_頼み([]), 眠る=lambda s: None, 枠=枠)
    assert 時.眠り == [60.0]


class _値の頼み(_頼み):
    pass


class _作り物のSheets:
    """spreadsheets().values().batchGet / get を数える作り物。"""
    def __init__(self, 返す):
        self.返す, self.まとめ, self.一つ = 返す, 0, 0

    def spreadsheets(self):
        return self

    def values(self):
        return self

    def batchGet(self, *, spreadsheetId, ranges, **kw):
        self.まとめ += 1
        return _頼み([], {"valueRanges": [{"values": self.返す.get(r, [])} for r in ranges]})

    def get(self, **kw):
        self.一つ += 1
        return _頼み([], {"values": []})


def test_表をまとめて読むは1回の頼みで並びのまま返す():
    s = _作り物のSheets({"'甲'!A1:ZZ": [["1", 2]], "'乙'!A1:ZZ": [["x"]]})
    口 = _google.Googleの口(None, s, 枠=_google._分の枠(5, 時計=lambda: 0.0, 眠る=lambda s: None))
    assert 口.表をまとめて読む("id", ["'乙'!A1:ZZ", "'甲'!A1:ZZ", "'丙'!A1:ZZ"]) == [[["x"]], [["1", "2"]], []]
    assert s.まとめ == 1 and s.一つ == 0
    assert 口.表をまとめて読む("id", []) == [] and s.まとめ == 1


def test_まとめて読むは持たない口では1つずつ読む():
    import drive口

    class 古い口:
        def __init__(self):
            self.読んだ = []

        def 表を読む(self, sid, r):
            self.読んだ.append(r)
            return [[r]]

    口 = 古い口()
    assert drive口.まとめて読む(口, "id", ["a", "b"]) == [[["a"]], [["b"]]]
    assert 口.読んだ == ["a", "b"]


def test_429が尽きた訳は打ち直す時を言う():
    import drive口
    with pytest.raises(drive口.上限) as e:
        _google._実行(_頼み([_赤(429)] * 10), 眠る=lambda s: None)
    assert "打ち直す" in str(e.value) and "429" in str(e.value)


class _見出しつきの赤(Exception):
    """googleapiclient の赤と同じく resp が見出しを小文字の名で持つ dict（status も持つ）。"""
    def __init__(self, 状態, 見出し):
        super().__init__(f"作り物の赤 {状態}")
        self.resp = type("_resp", (dict,), {})(見出し)
        self.resp.status = 状態


def test_429にRetry_Afterがあればその秒を待ち_無ければ倍の待ち():
    # 前: Retry-After を読まず、Google が 7 秒待てと言っても 1・2 秒で打ち直して額を外した
    # 後: Retry-After があればその秒をそのまま待つ。無い赤は今まで通り倍の待ち（打ち直しの場所は _実行 の 1 か所のまま）
    眠り = []
    r = _頼み([_見出しつきの赤(429, {"retry-after": "7"}), _赤(429), _見出しつきの赤(429, {"retry-after": "日付の形"})])
    assert _google._実行(r, 眠る=眠り.append, 乱=lambda: 0.5) == "済"
    assert 眠り == [7, 2, 4] and r.打った == 4   # 2 回目・3 回目は Retry-After が無い（秒でない）＝倍の待ち


def test_Retry_Afterが1分の枠より長ければ待たずに上限で止め_言われた秒を訳に書く():
    import drive口
    眠り = []
    r = _頼み([_見出しつきの赤(429, {"retry-after": "120"})])
    with pytest.raises(drive口.上限で書けない, match="120 秒"):
        _google._実行(r, 眠る=眠り.append, 書く=True, 乱=lambda: 0.5)
    assert 眠り == [] and r.打った == 1


def test_Retry_Afterに従っても1分の枠が戻った後も赤なら上限で止める():
    import drive口
    眠り = []
    r = _頼み([_見出しつきの赤(429, {"retry-after": "40"})] * 5)
    with pytest.raises(drive口.上限, match="枠が戻った後も"):
        _google._実行(r, 眠る=眠り.append, 乱=lambda: 0.5)
    assert 眠り == [40, 40] and r.打った == 3   # 80 秒待った後の打ちも赤＝止める


@pytest.mark.parametrize("秒", ["0", "0.01", "0.4", "1"])
def test_Retry_Afterが0や倍の待ちより短い秒でも倍の待ちを下限にし_枠の後の1回で止まる(秒):
    # 前: 言われた秒をそのまま待ち、Retry-After: 0 が続くと眠らずに打ち直し続けて止まらなかった
    # 後: 待ち＝max(倍の待ち, 言われた秒)。待ちの和は枠の戻る秒へ進み、枠が戻った後の打ちも赤なら上限で止まる
    import drive口
    眠り, 前の和 = [], []
    r = _頼み([_見出しつきの赤(429, {"retry-after": 秒})] * 50)
    元 = r.execute

    def 打つ():
        前の和.append(sum(眠り))
        return 元()
    r.execute = 打つ
    with pytest.raises(drive口.上限, match="枠が戻った後も"):
        _google._実行(r, 眠る=眠り.append, 乱=lambda: 0.5)
    assert 眠り[:5] == [max(1, float(秒)), 2, 4, 8, 16]
    assert _google._枠の戻る秒 <= 前の和[-1] < _google._枠の戻る秒 + 1
    assert all(t < _google._枠の戻る秒 for t in 前の和[:-1]) and r.打った == 7


def test_Retry_Afterが倍の待ちより長ければその秒を待つ():
    眠り = []
    r = _頼み([_見出しつきの赤(429, {"retry-after": "3"}), _見出しつきの赤(429, {"retry-after": "1"})])
    assert _google._実行(r, 眠る=眠り.append, 乱=lambda: 0.5) == "済"
    assert 眠り == [3, 2]   # 1 回目は言われた 3 秒＞倍の 1 秒・2 回目は倍の 2 秒＞言われた 1 秒
