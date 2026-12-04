"""見張り: 移しが途中で崩れた時、`道具/移しを当てる.py --戻す <崩れた回しの初めの時>` が 9_履歴 の控えから元の値へ戻す（V44）。
  - 崩れ方: 移しが書いた後に止まった（版は前のまま）＋人の手の書き（値を変える・行を足す・控えに無いタブを足す）。
  - 乾いた回しは並べるだけ（Drive を変えない）。--当てる で控えと同じ値に戻り、戻す前の値の控えと記録（済んだ）が 9_履歴 に在る。
  - Drive の版は書かない。同じ命令の回し直しは書く物 0。
値は全部作り物（実の会社・人・額・id を持たない）。
"""
import importlib.util
import json
from datetime import timedelta
from pathlib import Path


from 初期設定 import 型の口

根 = Path(__file__).resolve().parents[2]


def _読む(名, path):
    s = importlib.util.spec_from_file_location(名, path)
    m = importlib.util.module_from_spec(s)
    s.loader.exec_module(m)
    return m


前 = _読む("移しの締めと計算_戻しの試験", Path(__file__).with_name("test_作り物_移しの締めと計算.py"))
照 = _読む("移しの後の照らし_戻しの試験", Path(__file__).with_name("test_作り物_移しの後の照らし.py"))
当 = 前.当
戻 = 当.戻
時 = f"{前.今:%Y-%m-%d_%H%M%S}"


def _履歴(d):
    i = next(i for i, x in d.物.items() if x["name"] == 型の口.名("履歴"))
    return {x["name"]: x["id"] for x in d.子を並べる(i)}


def _揃えた(d, sid):
    return {t: 戻._揃える(g) for t, g in d.物[sid]["タブ"].items()}


def _崩れた事務所(monkeypatch, capsys, 先に=None):
    """移しを回し、書いた後・版を書く前に落とす（崩れた回し）。先に＝移しの前に事務所へ当てる物。"""
    d, r = 前._前の形の事務所()
    if 先に:
        先に(d)
    本物 = 当.移行を完了する

    def 書いて落ちる(口, 根id, *, 今=None):
        本物(口, 根id, 今=今)
        raise RuntimeError("途中で落ちた")

    monkeypatch.setattr(当, "移行を完了する", 書いて落ちる)
    assert 当.main(["--根", r, "--Driveの版を書く", "--当てる"], 口=d, 今=前.今) == 3
    monkeypatch.setattr(当, "移行を完了する", 本物)
    capsys.readouterr()
    return d, r


def test_崩れた移しを控えから戻す_乾いた回しは変えず_当てると控えと同じ値になり_回し直しは0(capsys, monkeypatch):
    d, r = _崩れた事務所(monkeypatch, capsys)
    元の版 = 照._版(d)
    控えたち = {n: i for n, i in _履歴(d).items() if n.startswith(f"控え_{時[:10]}")}
    assert 控えたち, "移しが控えを置いていない"
    # 戻す元: 元の名ごとに一番早い控え
    案 = 戻.案を組む(当._版まで移す口(d), r, 戻.時を読む(時), "道具/移しを当てる.py")
    元 = {x["元の名"]: (x["_シート"], x["控え"]) for x in 案["物"]}
    assert 元 and all(v[1] in 控えたち for v in 元.values())
    # 人の手の崩れも足す: 1 冊目の 1 つ目のタブの値を変え、行を 2 つ足し、控えに無いタブを足す
    sid = next(iter(元.values()))[0]
    タブ = next(iter(d.物[sid]["タブ"]))
    d.物[sid]["タブ"][タブ].extend([["作り物の行", "1"], ["作り物の行", "2"]])
    d.物[sid]["タブ"][タブ][0] = ["見出しを書き換えた"] + list(d.物[sid]["タブ"][タブ][0][1:])
    d.タブを足す(sid, ["移しが作ったタブ"])
    d.表へ書く(sid, "移しが作ったタブ!A1", [["作った値"]])
    capsys.readouterr()

    # 乾いた回し: 並べるだけ
    前の中身 = {k: _揃えた(d, v[0]) for k, v in 元.items()}
    n = 当.main(["--根", r, "--戻す", 時], 口=d, 今=前.今 + timedelta(hours=1))
    c = capsys.readouterr()
    assert n == 0, c.err
    out = json.loads(c.out)
    assert out["乾いた回し"] is True and out["戻す"]["物"]
    assert {k: _揃えた(d, v[0]) for k, v in 元.items()} == 前の中身
    assert "移しが作ったタブ" in json.dumps(out, ensure_ascii=False)

    # 当てる
    後の時 = 前.今 + timedelta(hours=1)
    n = 当.main(["--根", r, "--戻す", 時, "--当てる"], 口=d, 今=後の時)
    c = capsys.readouterr()
    assert n == 0, c.err
    out = json.loads(c.out)
    for 元の名, (s, 控え) in 元.items():
        控えの中身 = _揃えた(d, 控えたち[控え])
        今の中身 = _揃えた(d, s)
        assert {t: g for t, g in 今の中身.items() if t in 控えの中身} == 控えの中身, 元の名
        assert all(not g for t, g in 今の中身.items() if t not in 控えの中身), 元の名
    assert 照._版(d) == 元の版   # 版は書かない
    名たち = _履歴(d)
    記録 = [n for n in 名たち if n.startswith(戻.記録の頭)]
    assert 記録 == [out["戻した"]["記録"]]
    中身 = json.loads(d.字を読む(名たち[記録[0]]))
    assert 中身["状態"] == "済んだ" and set(中身["戻す元の控え"]) == set(元)
    assert all(n in 名たち and n.startswith(f"控え_{後の時:%Y-%m-%d_%H%M%S}") for n in 中身["控え"])   # 戻す前の値の控え
    assert "id" not in c.out.lower().replace("顧客id", "")

    # 回し直し: 書く物 0（記録も足さない）
    n = 当.main(["--根", r, "--戻す", 時, "--当てる"], 口=d, 今=後の時 + timedelta(minutes=5))
    c = capsys.readouterr()
    assert n == 0 and "戻す物は無い" in c.err, c.err
    assert [n for n in _履歴(d) if n.startswith(戻.記録の頭)] == 記録


日付の形 = {"type": "DATE", "pattern": "yyyy/mm/dd"}
数の形 = {"type": "NUMBER", "pattern": "#,##0"}


def _数と日付を持たせる(d):
    """移しの前の事務所の数の字のセルを、実の Sheets と同じく数の型と表示の形で持たせる（表を読む の字は変わらない）。
    奇数番目は日付（日の通し番号＋日付の形）、偶数番目は数（＋数の形）。"""
    n = 0
    for i, x in d.物.items():
        for タブ, g in x.get("タブ", {}).items():
            for ri, row in enumerate(g):
                for ci, v in enumerate(row):
                    if isinstance(v, str) and v.isdigit() and not v.startswith("0"):
                        日付 = n % 2 == 0
                        row[ci] = 46000 + n if 日付 else int(v)
                        x.setdefault("形", {}).setdefault(タブ, {})[(ri, ci)] = dict(日付の形 if 日付 else 数の形)
                        n += 1
    assert n >= 2


def test_戻すと数と日付は控えた時の型と表示の形のまま戻り_字に化けない(capsys, monkeypatch):
    d, r = _崩れた事務所(monkeypatch, capsys, 先に=_数と日付を持たせる)
    案 = 戻.案を組む(当._版まで移す口(d), r, 戻.時を読む(時), "道具/移しを当てる.py")
    元 = {x["元の名"]: (x["_シート"], x["控え"]) for x in 案["物"]}
    控えたち = _履歴(d)
    # 崩れ: 型を持つセルを全部、人が RAW の字で上書きし表示の形も外した（実の Sheets で 46000 が日付でなく字の「46000」になった形）
    化けた = 0
    for 元の名, (s, _) in 元.items():
        for タブ, 形 in list(d.物[s].get("形", {}).items()):
            for (ri, ci) in list(形):
                g = d.物[s]["タブ"][タブ]
                if ri < len(g) and ci < len(g[ri]) and isinstance(g[ri][ci], int) and not isinstance(g[ri][ci], bool):
                    g[ri][ci] = str(g[ri][ci])
                    del 形[(ri, ci)]
                    化けた += 1
    assert 化けた, "控えた冊に数のセルが無い（試験の前提が崩れた）"
    capsys.readouterr()

    n = 当.main(["--根", r, "--戻す", 時, "--当てる"], 口=d, 今=前.今 + timedelta(hours=1))
    c = capsys.readouterr()
    assert n == 0, c.err
    型を持つ = 0
    for 元の名, (s, 控え) in 元.items():
        k = 控えたち[控え]
        for タブ in d.物[k]["タブ"]:
            控えのセル = 戻._揃える(d.セルを読む(k, タブ))
            assert 戻._揃える(d.セルを読む(s, タブ)) == 控えのセル, (元の名, タブ)
            型を持つ += sum(1 for row in 控えのセル for c in row if c[0] == "数" and c[2])
    assert 型を持つ >= 2   # 数と日付の型と形まで照らした（字だけの照らしで緑にならない）
    assert json.dumps(日付の形, sort_keys=True) in {
        c[2] for s, _ in 元.values() for t in d.物[s]["タブ"] for row in 戻._揃える(d.セルを読む(s, t)) for c in row}


def test_式のセルは値で書かず_式だけのタブは式で戻し_式のセルが違えば戻せないで3():
    揃 = 戻._揃える
    書き = 戻.タブの書き(揃([["=A2"]]), 揃([["字"]]))
    assert 書き["式"] == "=A2" and not 書き["書く"]
    書き = 戻.タブの書き(揃([["項目", "値"], ["a", "=B1"], ["b", "2"]]), 揃([["項目", "値"], ["a", "=B1"], ["b", "3"], ["c", "4"]]))
    assert 書き["書く"] == [("A3", [[("字", "b", ""), ("字", "2", "")], [戻.空, 戻.空]])] and not 書き["戻せない"]
    書き = 戻.タブの書き(揃([["a", "=B9", "x"]]), 揃([["z", "9", "y"]]))
    assert 書き["書く"] == [("A1", [[("字", "a", "")]]), ("C1", [[("字", "x", "")]])] and 書き["戻せない"] == [1]


def test_戻す時の形が違えば読まずに2で止まる(capsys):
    assert 当.main(["--根", "r", "--戻す", "2099-03-10"], 口=object()) == 2
    assert "形でない" in capsys.readouterr().err


def test_戻すは絞りや会社や版を書くと一緒に渡さない(capsys):
    assert 当.main(["--根", "r", "--戻す", 時, "--Driveの版を書く"], 口=object()) == 2
    assert "一緒に渡さない" in capsys.readouterr().err


def _崩れた回しが触らない物(d, r):
    from drive口 import 置き場 as 置
    案 = 戻.案を組む(当._版まで移す口(d), r, 戻.時を読む(時), "道具/移しを当てる.py")
    触った = {x["元の名"] for x in 案["物"]}
    事務所 = 置.事務所の物(当._版まで移す口(d), r)
    名 = next(n for n in 事務所 if n not in 触った and d.物.get(事務所[n], {}).get("タブ"))
    return 名, 事務所[名]


def test_崩れた回しの後に別の命令が控えて書いた時は_その書きを消さず戻せないで2(capsys, monkeypatch):
    """記録の無い控え（後の別の命令）が在れば、控えへ戻すと後の正しい書きを消す＝何も書かずに止める。"""
    from drive口 import 置き場 as 置
    d, r = _崩れた事務所(monkeypatch, capsys)
    名, sid = _崩れた回しが触らない物(d, r)
    置.事務所の物を控える(当._版まで移す口(d), r, 名, 前.今 + timedelta(minutes=30))
    タブ = next(iter(d.物[sid]["タブ"]))
    d.物[sid]["タブ"][タブ].append(["後の正しい書き", "1"])
    capsys.readouterr()
    n = 当.main(["--根", r, "--戻す", 時, "--当てる"], 口=d, 今=前.今 + timedelta(hours=1))
    c = capsys.readouterr()
    assert n == 2 and "どの記録の 控え にも無い" in c.err, c.err
    assert ["後の正しい書き", "1"] in d.物[sid]["タブ"][タブ]
    assert not [x for x in _履歴(d) if x.startswith(戻.記録の頭)]


def test_崩れた回しの後に移しでない道具の記録が在れば戻せないで2(capsys, monkeypatch):
    d, r = _崩れた事務所(monkeypatch, capsys)
    from 道具.移し import _記録の口 as 記
    記.始める(d, r, "古い問いの文を直した記録_", {"道具": "道具/古い問いの文を直す.py", "控え": []}, 前.今 + timedelta(minutes=30))
    capsys.readouterr()
    n = 当.main(["--根", r, "--戻す", 時], 口=d, 今=前.今 + timedelta(hours=1))
    assert n == 2 and "移しでない道具の記録" in capsys.readouterr().err


def test_移しの記録が無い時は戻さず2():
    d, r = 前._前の形の事務所()
    try:
        戻.案を組む(当._版まで移す口(d), r, 戻.時を読む(時), "道具/移しを当てる.py")
    except 戻.戻せない as e:
        assert "控え" in str(e) or "記録" in str(e)
    else:
        raise AssertionError("記録の無い時に戻す案を組んだ")


def test_戻せない所が在れば当てるでも何も書かず3(capsys, monkeypatch):
    d, r = _崩れた事務所(monkeypatch, capsys)
    案 = 戻.案を組む(当._版まで移す口(d), r, 戻.時を読む(時), "道具/移しを当てる.py")
    x = 案["物"][0]
    t = next(iter(x["タブ"]), None) or next(iter(d.物[x["_シート"]]["タブ"]))
    x["タブ"][t] = {"式": None, "書く": [("A1", [["戻す値"]])], "戻せない": [1], "足す": False, "控えの大きさ": (1, 1)}
    monkeypatch.setattr(戻, "案を組む", lambda *a, **k: 案)
    前の中身 = _揃えた(d, x["_シート"])
    n = 当.main(["--根", r, "--戻す", 時, "--当てる"], 口=d, 今=前.今 + timedelta(hours=1))
    assert n == 3 and "何も書かない" in capsys.readouterr().err
    assert _揃えた(d, x["_シート"]) == 前の中身
    assert not [y for y in _履歴(d) if y.startswith(戻.記録の頭)]


def test_控えの名たちは字1つも並びも名の並びで読む():
    from 道具.移し import _記録の口 as 記
    assert 記.控えの名たち({"控え": "控え_x"}) == ["控え_x"]
    assert 記.控えの名たち({"控え": ["控え_x", "控え_y"]}) == ["控え_x", "控え_y"]
    assert 記.控えの名たち({"控え": None}) == [] and 記.控えの名たち({}) == [] and 記.控えの名たち({"控え": ""}) == []


import pytest  # noqa: E402


@pytest.mark.parametrize("頭, 記録の形", [
    ("対応表へ移した記録_", {"道具": "道具/移し/対応表.py"}),                       # 道具/移し/対応表.py: 控え は字 1 つ
    ("移し_月の表の記録_", {"命令": "道具/移し/月の表.py"}),                         # 道具/移し/月の表.py: 命令 の鍵・控え は字 1 つ
    ("移しを当てた記録_", {"道具": "道具/移し/事務所の設定.py"}),                    # 道具/移し/事務所の設定.py: 控え は字 1 つ
    ("質問と回答を移した記録_", {"道具": "道具/移し/質問と回答.py"}),                # 道具/移し/質問と回答.py: 控え は字 1 つ
])
def test_部品の記録が控えを字1つで持っても戻す元に入る(頭, 記録の形):
    """部品の命令は記録の 控え に名を字 1 つで置く。その控えも戻す元に数え、「どの記録の 控え にも無い」で止めない。"""
    from drive口 import 置き場 as 置
    from 道具.移し import _記録の口 as 記
    d, r = 前._前の形の事務所()
    口 = 当._版まで移す口(d)
    事務所 = 置.事務所の物(口, r)
    名 = next(n for n in 事務所 if d.物.get(事務所[n], {}).get("タブ"))
    sid = 事務所[名]
    控え = 置.事務所の物を控える(口, r, 名, 前.今)
    記.始める(口, r, 頭, {**記録の形, "控え": 控え}, 前.今)
    タブ = next(iter(d.物[sid]["タブ"]))
    d.物[sid]["タブ"][タブ].append(["崩れた書き", "1"])
    案 = 戻.案を組む(口, r, 戻.時を読む(時), "道具/移しを当てる.py")
    assert [x["控え"] for x in 案["物"] if x["元の名"] == 名] == [控え]
