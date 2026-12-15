"""列を足す門（drive口.見出しへ列を足す）の試験: 後の版で型に足した列は、在るタブの見出しの終わりへ名だけを足す。
見出しが手順を組んだ時と違う・足す列が既に在る・足す所（見出しの右）に値が在る時は書かない（何の列か分からない値の上に名を付けない）。
足した後は見出しが 前の見出し＋足す列 で、値の行は足す前と同じ。作り物の Drive だけで照らす。"""
import pytest

import drive口
from drive口.作り物 import 作り物のDrive

表 = [["顧客ID", "社員ID", "氏名"], ["X", "1", "a"], ["X", "2", "b"]]


def _シート(格子):
    d = 作り物のDrive()
    s = d.シートを作る(d.根を作る(), "作り物のマスタ", ["社員"])
    d.表へ書く(s, "'社員'!A1", 格子)
    return d, s


def test_見出しの終わりへ名だけを足し_値の行は変えない():
    d, s = _シート(表)
    r = drive口.見出しへ列を足す(d, s, "社員", ["入社日", "退社日"], 表[0])
    後 = d.表を読む(s, drive口.範囲("社員"))
    assert drive口.見出しの字(後) == ["顧客ID", "社員ID", "氏名", "入社日", "退社日"]
    assert drive口.同じ中身(後[1:], 表[1:])
    assert r["位置"] == 3 and r["行の数"] == 2


def test_足せない時は書かない():
    d, s = _シート(表)
    with pytest.raises(drive口.版が違う):   # 見出しが組んだ時と違う
        drive口.見出しへ列を足す(d, s, "社員", ["入社日"], ["顧客ID", "社員ID"])
    with pytest.raises(drive口.版が違う):   # 既に在る
        drive口.見出しへ列を足す(d, s, "社員", ["氏名"], 表[0])
    with pytest.raises(drive口.版が違う):   # 同じ名が 2 度
        drive口.見出しへ列を足す(d, s, "社員", ["入社日", "入社日"], 表[0])
    assert d.表を読む(s, drive口.範囲("社員")) == 表

    d, s = _シート([表[0], ["X", "1", "a", "見出しの無い値"]])
    with pytest.raises(drive口.版が違う):   # 見出しの右に値が在る
        drive口.見出しへ列を足す(d, s, "社員", ["入社日"], 表[0])
    assert drive口.見出しの字(d.表を読む(s, drive口.範囲("社員"))) == 表[0]


def test_見出しの無いタブには足さない():
    with pytest.raises(drive口.版が違う):
        drive口.足す列を見る([], ["入社日"])


def test_要る列と鍵の列は空で足さない():
    """空の鍵の列を足すと読む口（マスタを読む）の「見出しに無ければ止める」が外れ、鍵の空な人が黙って計算から消える。
    組む口は足せない に回し、手順を組まない（当てる命令も同じ 型の口.空で足せない列 で照らす）。"""
    import importlib.util
    import sys
    from pathlib import Path
    from 初期設定 import 型の口
    p = Path(__file__).resolve().parents[2] / "初期設定" / "質問と回答.py"
    spec = importlib.util.spec_from_file_location("質問と回答_試験_列を足す", p)
    m = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = m
    spec.loader.exec_module(m)
    マ = 型の口.名("マスタ")
    タブ = 型の口.タブの名(マ, "社員")
    型の頭 = 型の口.Driveの見出し(マ, "社員")
    前の形 = ["NO" if c == "社員ID" else c for c in 型の頭]   # 人の番号の列が前の名 NO のまま・社員ID が無い
    assert 型の口.空で足せない列(マ, "社員", 前の形, ["社員ID"])
    def 列の手順(r):   # 渡したタブの手順だけ（渡さない型のタブは本に無い＝タブを足す の手順になる）
        return [x for x in r["書く手順"] if x["タブ"] == タブ]
    r = m.型の列を足す({}, {タブ: [前の形, ["X", "1"]]})
    assert 列の手順(r) == [] and [x["タブ"] for x in r["足せない"]] == [タブ]
    鍵なし = [c for c in 型の頭 if c != "顧客ID"]
    assert 列の手順(m.型の列を足す({}, {タブ: [鍵なし]})) == []
    # 要る列でも鍵でもない列は足す
    任意 = next(c for c in 型の頭 if not 型の口.空で足せない列(マ, "社員", 型の頭, [c]))
    # 本のほかのタブが型どおり在る時だけ列の手順が出る（タブを足す 回は列の手順を組まず、もう一度回す）
    全部 = {型の口.タブの名(マ, t["タブ"]): [型の口.Driveの見出し(マ, t["タブ"])]
          for t in 型の口.シートの型("マスタ")["タブ"] if not t.get("本") and not 型の口.式だけのタブか(マ, t["タブ"])}
    r = m.型の列を足す({}, {**全部, タブ: [[c for c in 型の頭 if c != 任意]]})
    assert [x["列"] for x in r["書く手順"]] == [[任意]]
    r = m.型の列を足す({}, {タブ: [[c for c in 型の頭 if c != 任意]]})
    assert not any(x["する"] == "列を足す" for x in r["書く手順"]) and any("もう一度" in k for k in r["知らせ"])


def _読み込む(rel: str, 名: str):
    import importlib.util
    import sys
    from pathlib import Path
    spec = importlib.util.spec_from_file_location(名, Path(__file__).resolve().parents[2] / rel)
    m = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = m
    spec.loader.exec_module(m)
    return m


def test_本に無い型のタブを足して見出しを書き_在るタブは触らない():
    """後の版で型に足したタブ（段 5a のマスタの 12_休憩 など）が前の版で作った本に無いと、検品と月の回しが止まり続ける。
    型の列を足す は無いタブを タブを足す＋1 行目の見出しの 値を書く で返し、書く手順を当てる で当てると在るタブ・値は変わらず、
    2 回目は手順が出ない（式だけのタブ・別の本のタブは足さない）。"""
    from 初期設定 import 型の口
    問 = _読み込む("初期設定/質問と回答.py", "質問と回答_試験_タブを足す")
    当 = _読み込む("月次/書く手順を当てる.py", "書く手順を当てる_試験_タブを足す")
    マ = 型の口.名("マスタ")
    同じ本 = [t["タブ"] for t in 型の口.シートの型("マスタ")["タブ"] if not t.get("本")]
    無い = [t for t in 同じ本 if t in ("休憩", "会社の休み", "曜日の所定")]
    assert 無い, "型のマスタに段 5a のタブが無い（試験の前提を組み直す）"
    在る = [t for t in 同じ本 if t not in 無い and not 型の口.式だけのタブか(マ, t)]
    d = 作り物のDrive()
    根 = d.根を作る()
    ms = d.シートを作る(根, 型の口.Driveの名("マスタ"), [型の口.タブの名(マ, t) for t in 在る])
    for t in 在る:
        d.表へ書く(ms, f"'{型の口.タブの名(マ, t)}'!A1", [型の口.Driveの見出し(マ, t)])
    社員 = 型の口.タブの名(マ, "社員")
    d.表へ書く(ms, f"'{社員}'!A2", [["X", "1"]])
    qs = d.シートを作る(根, 問.ファイル(), [型の口.タブの名(問.シート, "問い")])

    def 読む(sid):
        名たち = d.タブを並べる(sid)
        return dict(zip(名たち, drive口.まとめて読む(d, sid, [drive口.範囲(x) for x in 名たち])))

    前 = 読む(ms)
    r = 問.型の列を足す(読む(qs), 前)
    足す = [(x["ファイル"], x["タブ"]) for x in r["書く手順"] if x["する"] == "タブを足す"]
    assert [t for f, t in 足す if f == 型の口.Driveの名("マスタ")] == [型の口.タブの名(マ, t) for t in 無い]
    assert all(x["する"] == "値を書く" and x["範囲"].startswith("A1:") for x in r["書く手順"][len(足す):])
    assert not any(x["する"] == "列を足す" for x in r["書く手順"])
    置き場 = {型の口.Driveの名("マスタ"): ms, 問.ファイル(): qs}
    code, out = 当._当てる(d, 置き場, {"手順": r["書く手順"]}, 支給月=None)
    assert code == 0, out
    後 = 読む(ms)
    assert all(後[k] == 前[k] for k in 前)
    for t in 無い:
        assert drive口.見出しの字(後[型の口.タブの名(マ, t)]) == 型の口.Driveの見出し(マ, t)
    assert 問.型の列を足す(読む(qs), 後)["書く手順"] == []


def test_空のタブへは見出しを書き_見出しの無い値の在るタブは足せない():
    from 初期設定 import 型の口
    問 = _読み込む("初期設定/質問と回答.py", "質問と回答_試験_空のタブ")
    マ = 型の口.名("マスタ")
    社員 = 型の口.タブの名(マ, "社員")
    r = 問.型の列を足す({}, {社員: []})
    書く = [x for x in r["書く手順"] if x["タブ"] == 社員]
    assert [x["する"] for x in 書く] == ["値を書く"] and 書く[0]["値"] == [型の口.Driveの見出し(マ, "社員")]
    r = 問.型の列を足す({}, {社員: [[], ["X", "1"]]})
    assert not [x for x in r["書く手順"] if x["タブ"] == 社員]
    assert [x["タブ"] for x in r["足せない"]] == [社員]
