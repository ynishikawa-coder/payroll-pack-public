"""決まりの md が Google ドキュメントで置かれた時、出す が 1 枚目のタブだけを黙って読まず「読めない」で止める。値は作り物だけ。

防ぐ故障: Google ドキュメントは中身の bytes を持たず、書き出し（files.export の text/plain）はタブのある文書の 1 枚目の
  タブしか出さない。同じ名のドキュメントが 1_決まり に在ると、2 枚目以降の決まりと例を黙って落として計算・確かめに渡す。
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import test_出す_置き場 as 置  # noqa: E402
from test_出す import 出す, 手  # noqa: E402

ドキュメントのmime = "application/vnd.google-apps.document"


def _回して赤を見る(monkeypatch, d, 根):
    import drive口
    monkeypatch.setattr(drive口, "開く", lambda **_: d)
    本の = 出す.読んで回す
    見た = {}

    def 読んで回す(口, 置き場, 会社, 支給月, 回, **kw):
        見た["赤"] = 本の(口, 置き場, 会社, 支給月, 回, **kw)[1]
        return {}, ["作り物の止め（ここで止める）"]
    monkeypatch.setattr(出す, "読んで回す", 読んで回す)
    出す.main(["--会社", 手.会社, "--支給月", "2099-01", "--回", "給与", "--根", 根])
    return 見た["赤"]


def test_給与のルールがドキュメントなら読まずに読めないの赤で止まる(monkeypatch, capsys):
    d, 根, ids = 置._事務所()
    d.物[ids["給与のルール"]]["mimeType"] = ドキュメントのmime   # 同じ名で置かれた Google ドキュメント（中身は 1 枚目だけの写し）
    赤 = _回して赤を見る(monkeypatch, d, 根)
    読めない = [r for r in 赤 if r.startswith("給与のルール.md が読めない")]
    assert len(読めない) == 1 and "1 枚目のタブ" in 読めない[0], 赤
    # 事務所の人に何をどこへ置き直すかが分かる字（関数の名を出さない）
    assert ".md のファイル" in 読めない[0] and "同じフォルダに同じ名で置き直して" in 読めない[0], 読めない
    assert "ファイルを読む" not in 読めない[0], 読めない
    assert not [r for r in 赤 if r.startswith("作業のルール.md が読めない")], 赤   # md の file のままの方は読む


def test_決まりがmdのfileなら読める(monkeypatch, capsys):
    d, 根, _ = 置._事務所()
    赤 = _回して赤を見る(monkeypatch, d, 根)
    assert not [r for r in 赤 if ".md が読めない" in r], 赤
