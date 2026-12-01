"""再現（台帳 3A-5・4-002-4）: 会社ごとの取り込みの形の 改行・取り込みの見出し・取り込みのクォート が
「形の鍵の外」で止まり、書き口は CRLF・見出しあり・要る時だけ囲む に決め打ちだった。

値は事務所のルール.md §1（会社ごとの小見出しで上書き）に書き、パックは鍵の口だけを持つ。値は作り物だけ。"""
import json
import subprocess
import sys
from pathlib import Path

import pytest

根 = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(根))
sys.path.insert(0, str(根 / "tests"))
import 始める入力の作り物 as 始める入力  # noqa: E402
from 出口 import 形 as 形の口  # noqa: E402
from 出口.名と版 import 名を付ける  # noqa: E402
from 出口.書き口 import 出す物  # noqa: E402


def _始める(入力: dict):
    p = subprocess.run([sys.executable, str(根 / "初期設定" / "始める.py")], input=json.dumps(入力, ensure_ascii=False),
                       capture_output=True, text=True)
    return p.returncode, p.stdout, p.stderr


def _止めた訳(入力):
    code, out, err = _始める(入力)
    assert code == 0, err[-400:]
    return json.loads(out)["止めた訳"]


def test_B2_取り込みの見出しとクォートを形として持つ():
    md = 始める入力.事務所のルール.replace("- 文字コード: UTF-8",
                                     "- 文字コード: UTF-8\n- 改行: CRLF\n- 取り込みの見出し: なし\n- 取り込みのクォート: いつも")
    訳 = _止めた訳(始める入力.入力(事務所のルール=md))
    assert not [x for x in 訳 if "形の鍵" in x], 訳


def _形(**足す):
    return 形の口.形を組む({"名": "作り物の給与ソフト", "鍵の欄": "作り物の番号", "文字コード": "UTF-8", **足す})


def _物(形):
    表 = (("作り物の番号", "氏名"), ("0001", "作り物 一"))
    return 出す物(物="取り込み", 名=名を付ける("取り込み", "作り物の会社", "2099-04", (), ()), 表=表,
               文字コード=形.文字コード, 区切り=形.区切り, 渡し方="CSV",
               改行=形.改行, 見出し=形.取り込みの見出し == "あり", クォート=形.取り込みのクォート)


def test_書かなければ前からの形():
    assert _物(_形()).csvの中身() == "作り物の番号,氏名\r\n0001,作り物 一\r\n".encode()


def test_改行と見出しとクォートを書いたとおりに出す():
    f = _形(改行="LF", 取り込みの見出し="なし", 取り込みのクォート="いつも")
    assert _物(f).csvの中身() == '"0001","作り物 一"\n'.encode()


@pytest.mark.parametrize("鍵,値", [("改行", "CR"), ("取り込みの見出し", "たぶん"), ("取り込みのクォート", "時々")])
def test_知らない値は止める(鍵, 値):
    with pytest.raises(ValueError, match=鍵):
        _形(**{鍵: 値})


def test_会社ごとの小見出しで上書きできる():
    md = 始める入力.事務所のルール.replace("## 2 つぎ", "### 作り物の会社\n- 取り込みの見出し: なし\n\n## 2 つぎ")
    d, 誤り = 形の口.形のmdを照らす(md, ("作り物の会社", "001"), [("作り物の会社", "001")])
    assert not 誤り, 誤り
    assert 形の口.形を組む(d).取り込みの見出し == "なし"
