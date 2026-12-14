"""確認ページの問いの人と問いの状態の出所（作り物のデータを使わない・コードの形だけを照らす）。

- ページの問いの人（about・who・切り抜きの shows・作る が返す 問いの人）は `_氏名` を通した氏名で出す（NO をそのまま出さない）。
- 問いの状態（まだ聞いていない・聞いている・答えた・取り下げ）は確認ページの側で字から決めない＝`初期設定/種.py` の
  `状態` と 1_問い の取り下げの印が決める。確認ページ・前の答え は状態の字を比べない。
"""
import ast
from pathlib import Path

根 = Path(__file__).resolve().parents[2]
_頁 = 根 / "確認ページ" / "確認ページ.py"
_前 = 根 / "確認ページ" / "前の答え.py"
_状態の字 = {"まだ聞いていない", "聞いている", "答えた"}


def _木(p: Path) -> ast.Module:
    return ast.parse(p.read_text(encoding="utf-8"))


def _呼ぶ名(node: ast.AST) -> set[str]:
    return {n.func.id for n in ast.walk(node) if isinstance(n, ast.Call) and isinstance(n.func, ast.Name)}


def _人の名を通すか(node: ast.AST) -> bool:
    """値が `_氏名` を呼ぶか、`_氏名` を通した並び（人）だけを指す。"""
    return "_氏名" in _呼ぶ名(node) or (isinstance(node, ast.Name) and node.id == "人")


def test_問いの人の欄は氏名を通して出す():
    木 = _木(_頁)
    見た = set()
    for d in ast.walk(木):
        if not isinstance(d, ast.Dict):
            continue
        for k, v in zip(d.keys, d.values):
            if isinstance(k, ast.Constant) and k.value in {"about", "who", "shows", "問いの人"}:
                見た.add(k.value)
                assert _人の名を通すか(v), f"{k.value} の値が _氏名 を通っていない（{_頁.name}:{v.lineno}）"
    assert 見た == {"about", "who", "shows", "問いの人"}, 見た
    人 = [a for a in ast.walk(木) if isinstance(a, ast.Assign) and any(isinstance(t, ast.Name) and t.id == "人" for t in a.targets)]
    assert 人 and all("_氏名" in _呼ぶ名(a.value) for a in 人)


def test_状態は確認ページの側で字から決めない():
    for p in (_頁, _前):
        for n in ast.walk(_木(p)):
            if isinstance(n, ast.Compare):
                字 = {c.value for c in [n.left, *n.comparators] if isinstance(c, ast.Constant)}
                assert not (字 & _状態の字), f"{p.name}:{n.lineno} が状態の字を比べている（状態は 種.状態 が出す）"
            if isinstance(n, ast.Attribute) and n.attr == "状態" and isinstance(n.ctx, ast.Store):
                raise AssertionError(f"{p.name}:{n.lineno} が問いの状態を書いている（状態は列に持たず 種.状態 が出す）")
