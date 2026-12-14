"""質問と回答の本の形（作り物のデータ無し）: 2_答え・3_振り分け のタブと 1_問い の 状態 の列を持たない・状態は 種.状態 が出す。

答えは 11_調べの記録 の行（方法＝答え）、振り分けは行の形（型.json「振り分けの行」）だけ、状態は列に持たず
`初期設定/種.py 状態` が 取り下げ・リンク・範囲 から出す。取り下げの訳に「答えた」は無い（答えた問いは下げない）。
"""
import importlib.util
import inspect
import json
from pathlib import Path

from 初期設定 import 型の口 as 口
from 初期設定 import 種
from 初期設定 import 質問と回答 as qa

根 = Path(__file__).resolve().parents[2]
_型 = json.loads((根 / "初期設定" / "型.json").read_text(encoding="utf-8"))


def _本():
    return next(s for s in _型["シート"] if s["シート"] == "質問と回答")


def _取り下げ():
    spec = importlib.util.spec_from_file_location("問いの取り下げ_形", 根 / "月次" / "問いの取り下げ.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def test_本のタブに答えと振り分けが無い_畳んだタブも持たない():
    本 = _本()
    assert sorted(t["タブ"] for t in 本["タブ"]) == ["一覧", "問い"]
    名たち = [t["名"] for t in 本["タブ"]]
    assert not any("答え" in n or "振り分け" in n for n in 名たち), 名たち
    assert "畳んだタブ" not in 本 and "畳んだタブの説明" not in 本


def test_1_問いの列に状態が無く範囲が在る():
    (問い,) = [t for t in _本()["タブ"] if t["タブ"] == "問い"]
    列 = [c["名"] for c in 問い["列"]]
    assert "状態" not in 列 and "範囲" in 列
    assert "状態" not in qa.問いの列 and qa.見出し("問い")[-1] == "範囲"


def test_0_一覧は状態を出さない():
    (一覧,) = [t for t in _本()["タブ"] if t["タブ"] == "一覧"]
    assert "状態" not in 一覧["見せる列"]
    assert "BYROW" not in 一覧["式"] and "状態" not in 一覧["式"]


def test_振り分けは行の形だけ_タブの名を口が持たない():
    assert [c["名"] for c in 口.振り分けの行()["列"]] == qa.見出し("振り分け")
    for f in (根 / "初期設定" / "質問と回答.py", 根 / "初期設定" / "型の口.py", 根 / "月次" / "問いの取り下げ.py"):
        s = f.read_text(encoding="utf-8")
        assert "2_答え" not in s and "3_振り分け" not in s, f


def test_状態は種の状態が出す():
    assert "_種.状態(" in inspect.getsource(qa._状態を出す)
    assert (qa.まだ聞いていない, qa.聞いている, qa.答えた, qa.取り下げ) == 種.状態たち


def test_取り下げの訳に答えたは無い():
    m = _取り下げ()
    assert "答えた" not in m.訳の種類 and "答えた" not in m.止める種類
    assert set(m.訳の種類) == set(種.取り下げの訳たち)
