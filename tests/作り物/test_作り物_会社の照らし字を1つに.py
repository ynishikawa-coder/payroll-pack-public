"""会社（呼び名・顧客ID）を照らして絞る所は、全部 1 つの照らす字（芯/字.会社の照らし字）を通り、合わない行は黙って落とさず止める。
作り物の値だけ（作り物の会社 C1・tests/初期設定/test_初期設定_給与の関所.py の作り物）。

防ぐ故障（#488 の同じ原因の残り）: 絞る所ごとに字のそろえ方が違い（strip だけ・str だけ・何もしない）、台帳の会社の列の
  前後の空白・全角の字で行が 0 行に落ち、止まらずに全員を仮（勤怠が無い）にした。
"""
import importlib.util
import sys
from pathlib import Path

import pytest

根 = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(根))
sys.path.insert(0, str(根 / "tests" / "月次"))
from 芯.字 import 会社の照らし字, 同じ会社か  # noqa: E402
import 月次  # noqa: E402


@pytest.mark.parametrize("字", ["作り物A", " 作り物A ", "作り物Ａ", "　作り物A\t", "作り物​A"])
def test_照らし字は前後の空白と全角半角と見えない字をそろえる(字):
    assert 会社の照らし字(字) == "作り物A" and 同じ会社か(字, "作り物A")


def test_照らし字は大小と中の空白を変えない_別の会社を同じにしない():
    assert not 同じ会社か("作り物a", "作り物A") and not 同じ会社か("作り物 A", "作り物A")


def test_空の会社は既定で合わない_空もを渡した所だけ合う():
    assert not 同じ会社か("", "作り物A") and not 同じ会社か(None, "作り物A") and 同じ会社か(" ", "作り物A", 空も=True)


def test_置き場の顧客IDを決めるも同じ照らし字():
    from drive口 import 置き場 as 置
    from 初期設定 import 型の口
    鍵 = 型の口.顧客IDの列()
    一覧 = [{鍵: "Q-作り物-1", "会社": "作り物A"}, {鍵: "Q-作り物-2", "会社": "作り物B"}]
    assert 置._顧客IDを決める(一覧, " 作り物Ａ ") == "Q-作り物-1"
    assert 置._顧客IDを決める(一覧, "Q-作り物-2 ") == "Q-作り物-2"
    with pytest.raises(置.引けない):
        置._顧客IDを決める(一覧, " ")


# ---- 月を回す の通し（作り物の会社 C1）----
import test_月次 as 月の試験  # noqa: E402


def _台帳の会社を替えて回す(tmp_path, monkeypatch, 替える):
    """確定した勤怠・確定した勤怠の区間の 会社 の列を 替える(行たち) で替えてから 月を回す へ渡す（台帳の書き違いの作り物）。"""
    元 = 月次.月を回す

    def 替えて回す(*a, **k):
        for 名 in ("確定した勤怠", "確定した勤怠の区間"):
            表 = k.get(名)
            if 表:
                i = list(表[0]).index("会社")
                k[名] = [表[0], *替える([list(r) for r in 表[1:]], i)]
        return 元(*a, **k)

    monkeypatch.setattr(月次, "月を回す", 替えて回す)
    return 月の試験._回す(tmp_path, 締まった勤怠=月の試験._締め())


def _前後の空白と全角に(行たち, i):
    for r in 行たち:
        r[i] = f" {str(r[i]).replace('C', 'Ｃ')}　"
    return 行たち


def test_台帳の会社の列が前後の空白と全角でも同じ人が出る(tmp_path, monkeypatch):
    _, _, 元 = 月の試験._回す(tmp_path / "元", 締まった勤怠=月の試験._締め())
    _, _, 替 = _台帳の会社を替えて回す(tmp_path / "替", monkeypatch, _前後の空白と全角に)
    assert 月の試験._出た人(替) == 月の試験._出た人(元) and 月の試験._出た人(元)["関所を通った"]


def test_台帳に知らない会社の行が在れば黙って落とさず止める_訳に会社の名を出さない(tmp_path, monkeypatch):
    def 知らない会社の行を足す(行たち, i):
        return [*行たち, *[[*r[:i], "C9-作り物の知らない会社", *r[i + 1:]] for r in 行たち[:1]]]

    with pytest.raises(ValueError, match="会社の列が合わない") as e:
        _台帳の会社を替えて回す(tmp_path, monkeypatch, 知らない会社の行を足す)
    assert "C9" not in str(e.value) and "管理表「会社」" in str(e.value)


def test_会社の一覧に在る別の会社の行は止めずに絞る():
    行 = [{"会社": "C1"}, {"会社": " 作り物B "}]
    月次._会社の列が合わなければ止める("C1", "2027.03支給", {}, {"会社の一覧": [("作り物B", "Q-作り物-2")]}, 行)
    with pytest.raises(ValueError, match="会社の列が合わない"):
        月次._会社の列が合わなければ止める("C1", "2027.03支給", {}, {}, 行)


# 会社の字の == / != / in のうち、照らし字を通さなくてよい物（会社の絞りでない）＝(file, 比べの字) と訳
_絞りでない比べ = {
    ("芯/計算/検査.py", "会社 == 法"): "皆勤の決まりの値（会社の決まり と 法の線）を比べる・会社の字でない",
    ("芯/計算/支給控除.py", "会社 == 法"): "同上",
    ("出口/名と版.py", "str(会社) != str(会社).strip()"): "前後の空白を拒む検査（同じ字の比べ）",
    ("初期設定/設問.py", "w.甲 == 口.段のタブ['会社']"): "タブの名の比べ",
    ("drive口/置き場.py", "会社の照らし字(r[鍵]) == 会社"): "会社 は直前で照らし字にした値",
    ("drive口/置き場.py", "会社の照らし字(r['会社']) == 会社"): "同上",
    ("初期設定/決まりを集める.py", "名 in 会社"): "会社＝会社の値の dict（項目の名を引く）・会社の字でない",
    ("drive口/置き場.py", "会社の照らし字(行.get(鍵)) != 顧客ID"): "顧客ID は直前で照らし字にした値",
    ("管理表/管理表.py", "顧客ID in 見出し(名)"): "顧客ID＝列の名（見出しの照らし）・会社の字でない",
    ("管理表/管理表.py", "顧客ID not in 今"): "同上",
    ("管理表/管理表.py", "k == 顧客ID"): "同上",
    ("管理表/管理表.py", "顧客ID not in 鍵"): "同上",
    ("管理表/管理表.py", "c in (顧客ID, '会社', '組')"): "同上",
    ("管理表/管理表.py", "顧客ID in h"): "同上",
    ("管理表/管理表.py", "顧客ID not in [c.strip() for c in 見]"): "同上",
    ("月次/月の根拠の保存.py", "顧客ID != 顧客ID.strip()"):
        "保存する根拠の参照キーに前後空白が無いことを拒否側で検査する。会社の行を絞る比較でない",
    ("月次/月の表.py", "change['顧客ID'] != p.get('顧客ID')"):
        "失敗時に返した復旧証拠の会社キーが復旧先と完全一致することを検証する。実物の会社行の選択でない",
}


_照らしの正本 = frozenset({"会社の照らし字", "同じ会社か"})


def _照らしの名(木) -> frozenset:
    """その file で 芯.字 の照らし字（会社の照らし字・同じ会社か）を指す名（as の別名も）。"""
    import ast
    名 = set(_照らしの正本)
    for a in ast.walk(木):
        if isinstance(a, ast.ImportFrom) and a.module == "芯.字":
            名 |= {x.asname or x.name for x in a.names if x.name in _照らしの正本}
    return frozenset(名)


def _生の会社か(e, 別名=frozenset(), 照らし=_照らしの正本) -> bool:
    """比べの片側が、照らし字を通していない会社の字か。照らし字（照らし＝その file で照らし字を指す名）でない
    包み（str(…)・_字(…)・形.値の字(…)・.strip() など、照らし字の外の字の直し）は全部剥いで中を見る
    ＝照らし字の外の直しは何を重ねても生の比べ（全角・見えない字で 0 件に落ちる）。
    別名: その file で 顧客IDの列() を入れた名（鍵 = 口.顧客IDの列() の 鍵）＝列を別名で引く添え字も会社の字。"""
    import ast
    while isinstance(e, ast.Call):
        f = e.func
        if isinstance(f, ast.Attribute) and not e.args and not e.keywords:   # x.strip()・x.lower() など
            e = f.value
        elif (isinstance(f, (ast.Name, ast.Attribute)) and len(e.args) == 1
              and (f.id if isinstance(f, ast.Name) else f.attr) not in 照らし | {"get", "_属", "値"}):
            e = e.args[0]                                                     # str(x)・_字(x)・形.値の字(x)
        else:
            break
    社の名 = {"会社", "会社名", "社", "i会社", "顧客ID"}   # 呼び名も顧客IDも会社の字
    社の列 = ("会社", "会社名", "顧客ID")
    if isinstance(e, ast.Name):
        return e.id in 社の名
    if isinstance(e, ast.Attribute):
        return e.attr in ("会社", "顧客ID")
    if isinstance(e, ast.Subscript):
        k = e.slice
        # 列を別名で引く添え字も会社の字: r[鍵]（その file で 鍵 = 顧客IDの列()）・r[口.顧客IDの列()]
        return ((isinstance(k, ast.Constant) and k.value in 社の列) or (isinstance(k, ast.Name) and k.id in 社の名 | 別名)
                or (isinstance(k, ast.Call) and getattr(k.func, "attr", getattr(k.func, "id", None)) == "顧客IDの列"))
    if isinstance(e, ast.Call) and isinstance(e.func, ast.Name) and e.func.id in ("_属", "値") and len(e.args) >= 2:
        return isinstance(e.args[1], ast.Constant) and e.args[1].value in 社の列
    if isinstance(e, ast.Call) and isinstance(e.func, ast.Attribute) and e.func.attr == "get" and e.args:
        return isinstance(e.args[0], ast.Constant) and e.args[0].value in 社の列
    return False


def _生の会社の比べ(根の下) -> list[str]:
    import ast
    当たり = []
    for d in 根の下:
        for p in sorted((根 / d).rglob("*.py")):
            名 = p.relative_to(根).as_posix()
            木 = ast.parse(p.read_text(encoding="utf-8"))
            別名 = frozenset(t.id for a in ast.walk(木) if isinstance(a, ast.Assign) and isinstance(a.value, ast.Call)
                           and getattr(a.value.func, "attr", getattr(a.value.func, "id", None)) == "顧客IDの列"
                           for t in a.targets if isinstance(t, ast.Name))
            照らし = _照らしの名(木)
            for n in ast.walk(木):
                if not isinstance(n, ast.Compare):
                    continue
                if any(isinstance(o, (ast.In, ast.NotIn)) for o in n.ops):
                    # 会社 in ("", 会社名) の形＝入れ物の中の会社の字も生の比べ（"" など字そのものは除く）
                    片たち = [n.left, *(x for c in n.comparators
                                       for x in (c.elts if isinstance(c, (ast.Tuple, ast.List, ast.Set)) else (c,)))]
                    片たち = [o for o in 片たち if not isinstance(o, ast.Constant)]
                    if len(片たち) < 2 and not any(isinstance(c, (ast.Tuple, ast.List, ast.Set)) for c in n.comparators):
                        continue
                elif any(isinstance(o, (ast.Eq, ast.NotEq)) for o in n.ops):
                    片たち = [n.left, *n.comparators]
                    if any(isinstance(o, ast.Constant) for o in 片たち):  # == "会社" など字そのものとの比べ
                        continue
                else:
                    continue
                if any(_生の会社か(o, 別名, 照らし) for o in 片たち) and (名, ast.unparse(n)) not in _絞りでない比べ:
                    当たり.append(f"{名}:{n.lineno}: {ast.unparse(n)}")
    return 当たり


def test_絞る所は全部照らし字を通る_生の会社の比べが残らない():
    """会社の字を == / != / in / not in でじかに比べる所が repo の動く物に戻らない（照らし字の外の比べ＝空白・全角 1 つで 0 行に落ちる）。
    正規表現でなく構文で見る＝.strip() == ・r[i会社] == ・!= ・c["会社"] != r["会社"] ・名 == 会社 の形も拾う。"""
    当たり = _生の会社の比べ(("入口", "芯", "出口", "月次", "初期設定", "drive口", "有給", "管理表"))
    assert not 当たり, 当たり


def test_生の会社の比べの見張りは_指摘の形を拾う(tmp_path, monkeypatch):
    """見張り自身の試験: レビューで漏れた形（_字(…).strip() in (…)＝照らし字でない包み・.strip() ==・r[i会社] ==・!=・c["会社"] != r["会社"]・名 == 会社・in ("", 会社名)・not in [...]）を拾い、照らし字を通した形は拾わない。"""
    (tmp_path / "x").mkdir()
    (tmp_path / "x" / "a.py").write_text(
        'a = [r for r in t if 形.値の字(r.get("会社")).strip() == 会社]\n'
        'b = [r for r in t if r[i会社] == 会社]\n'
        'c = 会社 != 進める.会社\n'
        'd = c["会社"] != r["会社"]\n'
        'e = 名 == 会社\n'
        'f = _社字(r.get("会社")) == _社字(会社)\n'
        'g = r.get("列") == "会社"\n'
        'h = [a for a in t if _字(a.get("会社")) in ("", 会社名)]\n'
        'i = 会社 not in [進める.会社]\n'
        'j = _社字(a.get("会社")) in ("", _社字(会社名))\n'
        'k = "会社" in r\n'
        '鍵 = 口.顧客IDの列()\n'
        'l = r[鍵] in 一覧\n'
        'm = r[口.顧客IDの列()] != c[口.顧客IDの列()]\n'
        'n = _社字(r[鍵]) in 一覧\n'
        'o = [q for q in t if _字(q.顧客ID).strip() in (_字(顧客ID).strip(), "")]\n'
        'from 芯.字 import 会社の照らし字 as _社字\n', encoding="utf-8")
    monkeypatch.setitem(globals(), "根", tmp_path)
    当たり = _生の会社の比べ(("x",))
    assert sorted(int(h.split(":")[1]) for h in 当たり) == [1, 2, 3, 4, 5, 8, 9, 13, 14, 16], 当たり



# ---- 会社の鍵（dict・set の鍵・tuple の鍵）も照らし字を通す（レビュー指摘: 台帳へ書く の _鍵 が生の字の tuple だった）----
# 比べ（== / in）だけでなく、会社の字を鍵に入れる所も 1 つの類として見る。鍵に生の字を入れると、引く側を照らし字にしても
# 字の違う同じ会社の人が別の鍵になり、黙って 0 件・別の人になる。
# 照らし字を通さなくてよい鍵＝(file, 鍵の字) と訳
_絞りでない鍵 = {
    ("月次/勤怠の照らし.py", "tuple((r[c] for c in 列))"): "行は 行に で会社を照らし字にした後の行",
    ("月次/勤怠の照らし.py", "(x['会社'], x['支給月'], x['NO'])"): "挙がり は照らし字にした後の行から作る",
    ("月次/勤怠の照らし.py", "(x['会社'], x['支給月'], x['NO'], x['日付'], x['区間の番号'])"): "挙がり は照らし字にした後の行から作る（止めた行の鍵）",
    ("月次/勤怠の照らし.py", "tuple((r.get(c, '') for c in 日の鍵の列))"): "行は 行に で会社を照らし字にした後の行",
    ("月次/締めの関所.py", "(str(r['会社']).strip(), str(r['支給月']).strip())"): "違う字の数を数え 2 つ以上で止める（既定で止まる側）",
    ("管理表/突き合わせの記録.py", "(x.支給月, x.会社)"): "同上（1 社・1 月でなければ止める）",
    ("管理表/突き合わせの記録.py", "(r.支給月, r.会社)"): "同上",
    ("出口/突き合わせ.py", "(r.支給月, r.会社, r.差の見立て, r.差の出所)"): "関所を通った芯の行（会社は芯の入口で照らし字にした値）を問いへ組む",
    ("芯/計算/__init__.py", "(x['支給月'], x['会社'], x['NO'])"): "芯の中の行（会社は芯の入口で照らし字にした値）",
    ("芯/集計/__init__.py", "(人['会社'], 人['NO'])"): "同上（問いに載せる人の名札）",
    ("初期設定/始める.py", "(str(r['支給月']), str(r['会社']), str(r['NO']))"): "答え合わせの道具へ渡す人の状態（引く側の 関所 が照らし字で引く）",
    ("初期設定/入口の文脈.py", "(月, str(a['会社']), NO)"): "人の状態・人の訳（引く側の 関所 が照らし字で引く）",
    ("月次/__init__.py", "tuple(('' if a.get(h) is None else str(a.get(h)) for h in 見出し))"): "出す表の行（鍵でない）",
    ("月次/月の表.py", "表.顧客ID"): "管理表 の口へ渡す 顧客ID（管理表 が字のまま・前後の空白だけ外して照らす＝1 字違いは別の会社）",
    ("月次/答えの書き戻し.py", "_字(r.get('会社'))"): "照らし字で外れた会社の名を訳に並べる集め（絞りは照らし字で済）",
    ("芯/計算/支給控除.py", "tuple((固定残業の覆う語[w] for w in 語たち))"): "語の鍵・会社の字でない",
    ("出口/出す.py", "tuple((str(r[i]) if i < len(r) and r[i] is not None else '' for i in pos))"):
        "保存前後の行全体を数えて新しく増えた実物だけを特定する。会社の選択キーでなく、各セルの完全一致が要る",
    ("出口/出す.py", "tuple((str(月次.台帳の形.値の字(r.get(c))) for c in 見出し))"):
        "予定した保存行全体を実物と完全一致で照合する。会社の字を正規化して別内容の行を保存済みとみなしてはいけない",
    ("管理表/月の状態.py", "tuple((工程たち[i] for i in idx[種]))"):
        "入力変更が影響する工程名の列挙。会社の値を持たない",
}


def _生の会社の鍵(根の下) -> list[str]:
    """会社の字を照らし字を通さず鍵に入れる所: dict・set の鍵（内包も）・setdefault/get/pop/add/discard の tuple・
    tuple の添え字・in の左の tuple・列を回して 行.get(c) を読む tuple(…)。会社と番号の表(…) に渡す dict は照らす側＝見ない。"""
    import ast

    def 生(e, 照, 別名):
        if isinstance(e, ast.Tuple):
            return any(生(x, 照, 別名) for x in e.elts if not isinstance(x, ast.Starred))
        return not isinstance(e, ast.Name) and _生の会社か(e, 別名, 照)

    def 照らしを呼ぶ(e, 照):
        return any(isinstance(c, ast.Call) and (getattr(c.func, "id", None) in 照 or getattr(c.func, "attr", None) in 照)
                   for c in ast.walk(e))

    def 列を回す鍵(n, 照):
        if not (isinstance(n, ast.Call) and getattr(n.func, "id", None) == "tuple" and n.args
                and isinstance(n.args[0], ast.GeneratorExp)):
            return False
        g = n.args[0]
        vs = {x.id for gen in g.generators for x in ast.walk(gen.target) if isinstance(x, ast.Name)}
        読む = any((isinstance(c, ast.Call) and getattr(c.func, "attr", None) == "get" and c.args
                   and isinstance(c.args[0], ast.Name) and c.args[0].id in vs)
                  or (isinstance(c, ast.Subscript) and isinstance(c.slice, ast.Name) and c.slice.id in vs)
                  for c in ast.walk(g.elt))
        return 読む and not 照らしを呼ぶ(g.elt, 照)

    当たり = []
    for d in 根の下:
        for p in sorted((根 / d).rglob("*.py")):
            名 = p.relative_to(根).as_posix()
            木 = ast.parse(p.read_text(encoding="utf-8"))
            照 = _照らしの名(木) | {"会社と番号の表"}
            別名 = frozenset(t.id for a in ast.walk(木) if isinstance(a, ast.Assign) and isinstance(a.value, ast.Call)
                           and getattr(a.value.func, "attr", getattr(a.value.func, "id", None)) == "顧客IDの列"
                           for t in a.targets if isinstance(t, ast.Name))
            照らす側 = {id(x) for c in ast.walk(木) if isinstance(c, ast.Call)
                      and getattr(c.func, "id", getattr(c.func, "attr", None)) == "会社と番号の表" for x in c.args}
            for n in ast.walk(木):
                if id(n) in 照らす側:
                    continue
                cs = []
                if isinstance(n, ast.DictComp):
                    cs = [n.key]
                elif isinstance(n, ast.SetComp):
                    cs = [n.elt]
                elif isinstance(n, ast.Dict):
                    cs = [k for k in n.keys if k is not None]
                elif isinstance(n, ast.Set):
                    cs = list(n.elts)
                elif (isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute)
                      and n.func.attr in ("setdefault", "get", "pop", "add", "discard") and n.args and isinstance(n.args[0], ast.Tuple)):
                    cs = [n.args[0]]
                elif isinstance(n, ast.Subscript) and isinstance(n.slice, ast.Tuple):
                    cs = [n.slice]
                elif (isinstance(n, ast.Compare) and any(isinstance(o, (ast.In, ast.NotIn)) for o in n.ops)
                      and isinstance(n.left, ast.Tuple)):
                    cs = [n.left]
                for c in cs:
                    if 生(c, 照, 別名) and (名, ast.unparse(c)) not in _絞りでない鍵:
                        当たり.append(f"{名}:{c.lineno}: {ast.unparse(c)}")
                if 列を回す鍵(n, 照) and (名, ast.unparse(n)) not in _絞りでない鍵:
                    当たり.append(f"{名}:{n.lineno}: {ast.unparse(n)}")
    return sorted(set(当たり))


def test_会社の鍵は全部照らし字を通る_生の会社の鍵が残らない():
    当たり = _生の会社の鍵(("入口", "芯", "出口", "月次", "初期設定", "drive口", "有給", "管理表"))
    assert not 当たり, 当たり


def test_生の会社の鍵の見張りは_指摘の形を拾う(tmp_path, monkeypatch):
    """見張り自身の試験: レビューで赤だった 台帳へ書く の古い _鍵（列を回して r.get(k) をそのまま tuple にする）と、
    tuple・set・setdefault・添え字・in の鍵を拾い、照らし字・会社と番号の表 を通した形は拾わない。"""
    (tmp_path / "x").mkdir()
    (tmp_path / "x" / "a.py").write_text(
        'def _鍵(r): return tuple(str(r.get(k, "")) for k in _鍵の列)\n'
        'a = {(r["会社"], r["NO"]): r for r in t}\n'
        'b = {(r.get("会社"), r.get("NO")) for r in t}\n'
        'c = 表.setdefault((x["支給月"], x["会社"], x["NO"]), [])\n'
        'd = 表[(a.会社, a.NO)]\n'
        'e = (r["会社"], r["NO"]) in 外\n'
        'f = {(_社字(r["会社"]), r["NO"]): r for r in t}\n'
        'g = 会社と番号の表({(r["会社"], r["NO"]): r for r in t})\n'
        'def _鍵2(r): return tuple(_社字(r.get(k, "")) if k == "会社" else str(r.get(k, "")) for k in _鍵の列)\n'
        'h = {(r["NO"], r["項目"]) for r in t}\n'
        'from 芯.字 import 会社の照らし字 as _社字\n', encoding="utf-8")
    monkeypatch.setitem(globals(), "根", tmp_path)
    当たり = _生の会社の鍵(("x",))
    assert sorted(int(h.split(":")[1]) for h in 当たり) == [1, 2, 3, 4, 5, 6], 当たり


def test_古い台帳へ書くの鍵は見張りで赤_今の鍵は緑(tmp_path, monkeypatch):
    """レビューで赤だった c046632 の 月次/台帳へ書く.py の _鍵（生の字の tuple）を見張りが拾い、今の _鍵 は拾わない。"""
    import ast
    今 = (根 / "月次" / "台帳へ書く.py").read_text(encoding="utf-8")
    今の鍵 = next(n for n in ast.parse(今).body if isinstance(n, ast.FunctionDef) and n.name == "_鍵")
    古い鍵 = ('def _鍵(d: dict, 列たち) -> tuple:\n'   # c046632 の 月次/台帳へ書く.py:390 のまま
            '    return tuple(支給月の字.読む(d.get(c)) if c == "支給月" else _字(d.get(c)) for c in 列たち)\n')
    (tmp_path / "x").mkdir()
    (tmp_path / "x" / "古い.py").write_text(古い鍵, encoding="utf-8")
    (tmp_path / "x" / "今.py").write_text("from 芯.字 import 会社の照らし字 as _社字\n" + ast.unparse(今の鍵) + "\n", encoding="utf-8")
    monkeypatch.setitem(globals(), "根", tmp_path)
    当たり = _生の会社の鍵(("x",))
    assert [h.split(":")[0] for h in 当たり] == ["x/古い.py"], 当たり


# ---- 確定した勤怠のシート: 台帳の会社（照らし字で書いた）と渡した会社の字が違っても同じ会社の行を読む（レビュー指摘 1）----
@pytest.mark.parametrize("台帳の字, 渡す字", [("作り物A", " 作り物Ａ "), ("作り物Ａ ", "作り物A"), ("作り物A", "作り物A​")])
def test_勤怠のシートは字の違う同じ会社の締まった勤怠を読む(台帳の字, 渡す字):
    名 = "月次_勤怠のシート_照らし"
    if 名 not in sys.modules:
        spec = importlib.util.spec_from_file_location(名, 根 / "月次" / "勤怠のシート.py")
        sys.modules[名] = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(sys.modules[名])
    シート = sys.modules[名]
    形 = 月次.台帳の形
    タブ = "締まった勤怠"
    h = list(形.見出し(タブ))
    行 = {"会社": 台帳の字, "支給月": "2026.12支給", "NO": "1"}
    別 = {"会社": "作り物B", "支給月": "2026.12支給", "NO": "2"}
    表 = [h, *[[r.get(c, "") for c in h] for r in (行, 別)]]
    当たり = シート._その月(表, タブ, 渡す字, シート.支給月の字.読む("2026.12支給"))
    assert [r["NO"] for r in 当たり] == ["1"]   # 0 行に落ちて素の合計へ黙って替わらない・別の会社は読まない


def test_仮の値の会社の字が違っても同じ会社の人は止まる_確定で出ない():
    """仮の人の鍵 (会社, NO) も照らし字＝仮の値が「作り物Ａ 」・計算の行が「作り物A」でも、その人は 止まった（§11.8）で関所が外す。
    出口へ行が 1 つも出ず、外した人に訳が付く（字が違うだけで確定で出る道を作らない）。"""
    from 初期設定 import 入口の文脈 as 文
    from 出口 import 関所
    鍵 = ("2026-12", "作り物A", "1")
    結果 = {"行": [{"支給月": "2026-12", "会社": "作り物A", "NO": "1", "項目": "基本給", "値": "1", "状態": "確定"}],
          "人の状態": {鍵: "確認済"}}
    z = 文.給与の関所へ(結果, [{"会社": "作り物Ａ ", "NO": "1", "項目": "所定", "拠り所": "作り物の見当"}])
    assert z["人の状態"][鍵] == "止まった"
    assert z["人の訳"][鍵]
    通 = 関所.通す(z["行"], z["人の状態"], z["人の訳"])
    assert 通.行たち == ()
    assert len(通.外した人たち) == 1


def test_月の表の行は顧客IDの前後の空白が違っても同じ会社の行を引く():
    """月の表の行の顧客ID が前後の空白つきでも同じ会社の行を引く（0 行に落ちて「行が無い」にならない）。
    顧客ID は字のまま照らす（1 字違い・全角は別の会社＝管理表 の口が拒む・test_管理表_顧客ID）。"""
    from 管理表 import 管理表 as 表
    行たち = [{"顧客ID": " Q-作り物-1 ", "支給年月": "202612", "回": "月"}, {"顧客ID": "Q-作り物-2", "支給年月": "202612", "回": "月"}]
    assert 表._探す(表.月の表, 行たち, {"顧客ID": "Q-作り物-1", "支給年月": "202612", "回": "月"}) == 0


def test_日の場面は台帳の会社の字が違っても同じ会社の行を数える(monkeypatch):
    """初期設定/日の場面 の 会社 in ("", 会社名) も照らし字＝前後の空白・全角の台帳の行を落とさない（別の会社の行は数えない）。"""
    from 初期設定 import 日の場面
    monkeypatch.setattr(日の場面, "_見つけ方", {"作り物の場面": lambda a, bs, *, 決=None: a is not None and bool(bs)})   # 行が在れば当たる
    A = [{"会社": " 作り物Ａ ", "NO": "1", "日付": "2026-12-01"}, {"会社": "作り物B", "NO": "2", "日付": "2026-12-01"},
         {"会社": "", "NO": "3", "日付": "2026-12-01"}]
    B = [{**a, "始め": "09:00", "終わり": "18:00"} for a in A]
    assert 日の場面.当たる人(A, B, "作り物A") == {"作り物の場面": {"1", "3"}}   # 空の会社の行は今までどおり数える


# ---- 重なりの照らしも照らし字の鍵（レビュー指摘: 生の字の重なりの照らしが、別の会社の置き場を通していた）----
# 「Q-作り物-1」と「Ｑ-作り物-1」は照らし字で同じ＝読む所（会社の置き場・管理表の段）では同じ会社になる。
# 登録の照らしが生の字で見ると 2 社として通り、読む所で A にも B の置き場（idB）が返った。どの重なりの照らしでも止める。
_同じ字の2つ = ("Q-作り物-1", "Ｑ-作り物-1")


def _格子(見出し, 行たち):
    return [list(見出し)] + [[r.get(c, "") for c in 見出し] for r in 行たち]


def test_照らし字で同じ2つの顧客IDは置き場の登録の照らしで止まる():
    from 初期設定 import 型の口
    鍵 = 型の口.顧客IDの列()
    a, b = _同じ字の2つ
    一覧 = _格子(型の口.見出し("管理表", "会社"),
               [{鍵: a, "会社": "作り物A", "組": "組1"}, {鍵: b, "会社": "作り物B", "組": "組1"}])
    置き場 = _格子(型の口.見出し("管理表", "置き場"),
                [{鍵: a, "会社": "作り物A", "組": "組1", "物": "会社の根", "ID": "idA"},
                 {鍵: b, "会社": "作り物B", "組": "組1", "物": "会社の根", "ID": "idB"}])
    赤 = 型の口.置き場の登録の赤(置き場, 一覧)
    assert any(r.タブ == "会社" and "重なる" in r.訳 for r in 赤), 赤      # 一覧の 顧客ID の重なり
    assert any(r.タブ == "置き場" and "重なる" in r.訳 for r in 赤), 赤          # (顧客ID, 物) の重なり
    # 一覧が 1 社でも、置き場の 2 行は照らし字で同じ (顧客ID, 物)＝止まる
    一覧1 = _格子(型の口.見出し("管理表", "会社"), [{鍵: a, "会社": "作り物A", "組": "組1"}])
    赤1 = 型の口.置き場の登録の赤(置き場, 一覧1)
    assert any(r.タブ == "置き場" and "重なる" in r.訳 for r in 赤1), 赤1


def test_照らし字で同じ置き場の顧客IDは会社の一覧の字と照らせる():
    """一覧は「Q-作り物-1」・置き場は「 Ｑ-作り物-1 」＝読む所で同じ会社なので、登録の照らしも同じ会社として組・呼び名を照らす。"""
    from 初期設定 import 型の口
    鍵 = 型の口.顧客IDの列()
    一覧 = _格子(型の口.見出し("管理表", "会社"), [{鍵: "Q-作り物-1", "会社": "作り物A", "組": "組1"}])
    置き場 = _格子(型の口.見出し("管理表", "置き場"),
                [{鍵: " Ｑ-作り物-1 ", "会社": "作り物A", "組": "組2", "物": "会社の根", "ID": "idA"}])
    赤 = 型の口.置き場の登録の赤(置き場, 一覧)
    assert any("組" in r.訳 and "違う" in r.訳 for r in 赤), 赤


def test_照らし字で同じ2つの顧客IDは管理表の会社の一覧を読むで止まる():
    import 管理表.管理表 as 管理表
    from 初期設定 import 型の口
    鍵 = 型の口.顧客IDの列()
    a, b = _同じ字の2つ
    一覧 = _格子(型の口.見出し("管理表", "会社"),
               [{鍵: a, "会社": "作り物A", "組": "組1"}, {鍵: b, "会社": "作り物B", "組": "組1"}])
    with pytest.raises(管理表.拒む, match="同じ顧客ID"):
        管理表.会社の一覧を読む(一覧)


# ---- 同じ問いか: 問いの表の顧客ID と渡す顧客ID の字（全角・空白・見えない字）が違っても同じ顧客の問いとして見る（レビュー指摘）----
@pytest.mark.parametrize("表の字, 渡す字", [("Ｑ-作り物-1", "Q-作り物-1"), ("Q-作り物-1", " Ｑ-作り物-1​")])
def test_同じ問いたちは字の違う同じ顧客IDの問いを見つける(表の字, 渡す字):
    from 初期設定 import 質問と回答 as qa
    t = qa.表(問いたち=[qa.問い(鍵="k1", 顧客ID=表の字, 聞いた支給月="", 聞いた日="", 文="作り物の問い？", リンク="")])
    assert [q.鍵 for q in qa.同じ問いたち(t, 渡す字, "作り物の問い？", "", False)] == ["k1"]
    assert qa.同じ問いたち(t, "Q-作り物-2", "作り物の問い？", "", False) == []


# ---- 鍵の類の振る舞い: 字の違う同じ会社を別の人・別の鍵にしない（見張りの見えない r.人 などの形もここで見る）----
def test_会社と番号の表は照らし字で鍵をそろえ_同じになる2つは止める():
    from 芯.字 import 会社と番号の表
    assert 会社と番号の表({(" Ｃ1 ", 1): "a"}) == {("C1", "1"): "a"}
    with pytest.raises(ValueError, match="NO 1 が 2 つ") as e:
        会社と番号の表({("C1", "1"): "a", ("Ｃ1", "1"): "b"})
    assert "C1" not in str(e.value) and "Ｃ1" not in str(e.value)   # 訳に会社の名を出さない


@pytest.mark.parametrize("状態の字", ["Ｃ1", " C1 ", "C1​"])
def test_関所は人の状態の会社の字が違っても仮の人を外す(状態の字):
    """人の状態だけが仮で、行と人の状態で会社の字が違う人を黙って通さない（c046632 の 通す は生の鍵で引き、通していた）。"""
    from 出口 import 関所
    rows = [{"支給月": "2027-02", "会社": "C1", "NO": n, "項目": "基本給", "値": "1", "状態": "確定"} for n in ("0001", "0002")]
    通 = 関所.通す(rows, {("2027-02", 状態の字, "0001"): "仮", ("2027-02", 状態の字, "0002"): "確認済"})
    assert {r.NO for r in 通.行たち} == {"0002"}
    assert [x.NO for x in 通.外した人たち] == ["0001"]


def test_関所は字の違う同じ人の状態が仮と確認済なら仮をとる():
    from 出口 import 関所
    rows = [{"支給月": "2027-02", "会社": "C1", "NO": "0001", "項目": "基本給", "値": "1", "状態": "確定"}]
    通 = 関所.通す(rows, {("2027-02", "C1", "0001"): "確認済", ("2027-02", "Ｃ1", "0001"): "仮"})
    assert not 通.行たち and [x.NO for x in 通.外した人たち] == ["0001"]


@pytest.mark.parametrize("訳の字", ["C1", "Ｃ1"])
def test_関所は呼び手の人の訳を外した人の理由に出す(訳の字):
    """人の訳の鍵を照らし字にそろえる時に、渡された 人の訳 を捨てない（仮の訳が理由から消えて人が読めなくならない）。"""
    from 出口 import 関所
    rows = [{"支給月": "2027-02", "会社": "C1", "NO": "0001", "項目": "基本給", "値": "1", "状態": "確定"}]
    通 = 関所.通す(rows, {("2027-02", "C1", "0001"): "仮"}, {("2027-02", 訳の字, "0001"): ["社保.標準報酬: 作り物の訳"]})
    assert [x.理由 for x in 通.外した人たち] == [("社保.標準報酬: 作り物の訳",)]


def _平均賃金の口():
    import importlib.util
    s = importlib.util.spec_from_file_location("試験_照らし字_台帳へ書く", 根 / "月次" / "台帳へ書く.py")
    書 = importlib.util.module_from_spec(s)
    s.loader.exec_module(書)
    from 月次 import 台帳の形
    見 = 台帳の形.型の口().見出し(台帳の形.型の口().名("台帳"), "平均賃金の元")
    行 = {"会社": "C1", "支給月": "2027-02", "NO": "0001", "賃金総額": "300000", "暦日数": "28",
         "日給時給の分の総額": "0", "労働日数": "20"}
    return 書, 台帳の形, 見, 行


@pytest.mark.parametrize("在る字", ["Ｃ1", " C1", "C1​"])
@pytest.mark.parametrize("記録の元, 訳", [("移行", "もう在る"), ("計算", "パックが締めた月")])
def test_平均賃金の元を移すは台帳の会社の字が違っても在る行と締めた月で止める(在る字, 記録の元, 訳):
    """c046632 の 台帳へ書く._鍵 は会社を生の字で鍵にし、字の違う同じ会社の在る行・締めた月を見落として 2 行目を足していた。"""
    書, 台帳の形, 見, 行 = _平均賃金の口()
    NO = "0001" if 記録の元 == "移行" else "0002"   # 締めた月は同じ月の別の人の行でも止まる
    在る = 台帳の形.表にする("平均賃金の元", [{**行, "会社": 在る字, "NO": NO, "氏名": "作り物 一", "元の仮": "", "記録の元": 記録の元}])
    with pytest.raises(書.台帳へ書く誤り, match=訳):
        書.平均賃金の元を移す([行], 今の台帳={"平均賃金の元": 在る}, 台帳の名="台帳_2027",
                         社員=[{"会社": "C1", "NO": "0001", "氏名": "作り物 一"}])
