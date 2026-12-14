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
    r = m.型の列を足す({}, {タブ: [前の形, ["X", "1"]]})
    assert r["書く手順"] == [] and [x["タブ"] for x in r["足せない"]] == [タブ]
    鍵なし = [c for c in 型の頭 if c != "顧客ID"]
    assert m.型の列を足す({}, {タブ: [鍵なし]})["書く手順"] == []
    # 要る列でも鍵でもない列は足す
    任意 = next(c for c in 型の頭 if not 型の口.空で足せない列(マ, "社員", 型の頭, [c]))
    r = m.型の列を足す({}, {タブ: [[c for c in 型の頭 if c != 任意]]})
    assert [x["列"] for x in r["書く手順"]] == [[任意]]
