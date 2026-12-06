"""Drive の口の 丸ごと写す（ファイルを複製する）と、シートを ファイルを読む で読まない守り。
シートの書き出し（CSV）は 1 枚目のタブしか出ない＝写しや控えが黙って 2 枚目以降を落とす。読む道を閉じ、写すのは Drive の中の
丸ごとの写し（files.copy）だけにする。作り物のDrive と、作り物の頼みで組んだ Googleの口 で照らす（本物の Google には触らない）。"""
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import drive口  # noqa: E402
from drive口 import _google  # noqa: E402
from drive口.作り物 import 作り物のDrive  # noqa: E402


def _二枚のシート():
    d = 作り物のDrive()
    根 = d.根を作る()
    履歴 = d.フォルダを作る(根, "9_履歴")
    s = d.シートを作る(根, "作り物の台帳", ["1_原本の勤怠（日）", "6_計算の結果（人ごと）"])
    d.表へ書く(s, drive口.範囲("1_原本の勤怠（日）", "A1"), [["NO", "日"], ["1", "20"]])
    d.表へ書く(s, drive口.範囲("6_計算の結果（人ごと）", "A1"), [["NO", "額"], ["1", "100"]])
    d.印を書く(s, "fake_mark", "x")
    return d, s, 履歴


def test_作り物_シートを丸ごと写すと全部のタブが写り元は変わらない():
    d, s, 履歴 = _二枚のシート()
    元の版 = d.版を読む(s)
    c = d.ファイルを複製する(s, 履歴, "作り物の台帳の控え")
    assert c != s and d.名で引く(履歴, "作り物の台帳の控え")["id"] == c
    assert d.タブを並べる(c) == ["1_原本の勤怠（日）", "6_計算の結果（人ごと）"]
    assert d.表を読む(c, drive口.範囲("6_計算の結果（人ごと）")) == [["NO", "額"], ["1", "100"]]
    assert d.格子を読む(c) == d.格子を読む(s)
    assert d.印を読む(c) == {}   # 印は file の物＝写さない
    # 写しは元と分かれている（写しへ書いても元は変わらない）
    d.表へ書く(c, drive口.範囲("6_計算の結果（人ごと）", "B2"), [["999"]])
    assert d.表を読む(s, drive口.範囲("6_計算の結果（人ごと）")) == [["NO", "額"], ["1", "100"]]
    assert d.版を読む(s) == 元の版


def test_作り物_中身のfileも丸ごと写す_フォルダと無いidは見つからない():
    d = 作り物のDrive()
    根 = d.根を作る()
    f = d.ファイルを置く(根, "作り物.xlsx", b"\x00\x01", "application/octet-stream")
    c = d.ファイルを複製する(f, 根, "作り物の写し.xlsx")
    assert d.ファイルを読む(c) == b"\x00\x01" and d.物[c]["mimeType"] == "application/octet-stream"
    with pytest.raises(drive口.見つからない):
        d.ファイルを複製する(根, 根, "x")
    with pytest.raises(drive口.見つからない):
        d.ファイルを複製する("無い", 根, "x")


def test_作り物_シートはファイルを読むで読めない():
    d, s, _ = _二枚のシート()
    with pytest.raises(drive口.シートは読めない) as e:
        d.ファイルを読む(s)
    assert "1 枚目" in drive口.訳(e.value)


class _頼み:
    def __init__(self, 帳, 名, 値):
        self.帳, self.名, self.値 = 帳, 名, 値

    def execute(self):
        self.帳.append(self.名)
        return self.値


class _作り物の頼み先:
    def __init__(self, mime):
        self.mime, self.帳, self.写した = mime, [], None

    def files(self):
        return self

    def get(self, **_):
        return _頼み(self.帳, "files.mime", {"mimeType": self.mime})

    def export(self, **_):
        return _頼み(self.帳, "files.export", "1 枚目だけ".encode())

    def get_media(self, **_):
        return _頼み(self.帳, "files.media", "中身".encode())

    def copy(self, *, fileId, body, fields, **kw):
        self.写した = SimpleNamespace(元=fileId, body=body, kw=kw)
        return _頼み(self.帳, "files.copy", {"id": "作り物-写し"})


@pytest.fixture(autouse=True)
def _眠らない(monkeypatch):
    import time
    monkeypatch.setattr(time, "sleep", lambda s: None)


def test_実の口_シートは書き出さずに止まる():
    先 = _作り物の頼み先(_google.シートのmime)
    口 = _google.Googleの口(先, 先)
    with pytest.raises(drive口.シートは読めない):
        口.ファイルを読む("作り物-1")
    assert "files.export" not in 先.帳


def test_実の口_丸ごと写すはfiles_copyを1回_親と名を渡す():
    先 = _作り物の頼み先(_google.シートのmime)
    口 = _google.Googleの口(先, 先)
    assert 口.ファイルを複製する("作り物-1", "作り物-履歴", "作り物の控え") == "作り物-写し"
    assert 先.帳 == ["files.copy"]
    assert 先.写した.元 == "作り物-1" and 先.写した.body == {"name": "作り物の控え", "parents": ["作り物-履歴"]}
    assert 先.写した.kw.get("supportsAllDrives") is True


def test_実の口_中身のfileは今までどおり読む():
    先 = _作り物の頼み先("application/octet-stream")
    assert _google.Googleの口(先, 先).ファイルを読む("作り物-1") == "中身".encode()


# ── Google ドキュメント（とほかの Google の物）も書き出して読まない ─────────────────────────
ドキュメントのmime = "application/vnd.google-apps.document"


def test_実の口_ドキュメントは書き出さずに止まる():
    先 = _作り物の頼み先(ドキュメントのmime)
    with pytest.raises(drive口.Googleの物は読めない) as e:
        _google.Googleの口(先, 先).ファイルを読む("作り物-1")
    assert "files.export" not in 先.帳 and "files.media" not in 先.帳
    assert "1 枚目のタブ" in drive口.訳(e.value) and ドキュメントのmime in drive口.訳(e.value)


def test_実の口_字を読むもドキュメントを拒む():
    先 = _作り物の頼み先(ドキュメントのmime)
    with pytest.raises(drive口.Googleの物は読めない):
        _google.Googleの口(先, 先).字を読む("作り物-1")
    assert "files.export" not in 先.帳


def test_作り物_ドキュメントは中身があっても読まない():
    d = 作り物のDrive()
    根 = d.根を作る("作り物の根")
    i = d._作る(根, "作り物の決まり", ドキュメントのmime, 中身="1 枚目だけ".encode())
    with pytest.raises(drive口.Googleの物は読めない):
        d.ファイルを読む(i)
    with pytest.raises(drive口.Googleの物は読めない):
        d.字を読む(i)


def test_シートは読めないはGoogleの物は読めないの一種():
    assert issubclass(drive口.シートは読めない, drive口.Googleの物は読めない)
    assert drive口.Googleの物は読めない in drive口._訳を出してよい赤


@pytest.mark.parametrize("種類, 名, 置き間違い", [
    ("document", "ドキュメント", True), ("spreadsheet", "スプレッドシート", True), ("presentation", "スライド", True),
    ("form", "フォーム", True), ("folder", "フォルダ", False), ("shortcut", "ショートカット", False), ("script", "物", False)])
def test_読めない訳は物の種類ごと_コードの渡し間違いは事務所に置き直させない(種類, 名, 置き間違い):
    e = drive口.Googleの物は読めない(f"application/vnd.google-apps.{種類}")
    字 = drive口.訳(e)
    assert f"Google の{名}" in 字 and e.置き間違いか is 置き間違い
    assert ("1 枚目のタブ" in 字) is (種類 in ("document", "spreadsheet"))   # スライド・フォルダにタブの訳を言わない
    assert ("置き直して" in 字) is 置き間違い and ("開発の誤り" in 字) is (not 置き間違い)
