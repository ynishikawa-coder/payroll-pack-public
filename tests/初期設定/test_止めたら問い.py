"""止めと問いを 1 本にする決まりの照らし（規律・形だけ・作り物の会社のデータは使わない）。

1. 問いを後へ回す所（`後に`・`来月から`）は、束ねた後の種の人と今月止まった人を照らした `止めている` を見る
   ＝止まった人の問いは今月に出て、答えが今月の値に入り止まりが消える（印は種に持たせない＝束ねて落ちない）
2. 「後で」（起きた時に確かめる）に付く 反映しない の振り分けは `後に` の問いにだけ付く＝止まった人の問いは
   後で・反映しない で閉じて止めだけ残る事が無い
3. 止まった人は、月次が返す止まった人（関所で外した人・締まっていない人）の鍵から読み、口が まとめる へ渡す
4. 止まった人の種は、来月から効くと決まった前の問いだけを聞いた物から外す（振り分けの無い開いた問いは出し直しに入る）
5. 止まった人の問いで選択肢がどれも 反映しない（答えても止めが消えない）なら出さずに差し戻す
6. 月次の問いは止めと同じ道だけ（誰も止めない 関門 の束を持たない）
"""
import ast
import sys
from pathlib import Path

根 = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(根))

設問の字 = (根 / "初期設定" / "設問.py").read_text(encoding="utf-8")
月次の字 = (根 / "月次" / "__init__.py").read_text(encoding="utf-8")
設問の木 = ast.parse(設問の字)


def _関数(名: str) -> ast.FunctionDef:
    return next(n for n in ast.walk(設問の木) if isinstance(n, ast.FunctionDef) and n.name == 名)


def _代入(関数: ast.FunctionDef, 名: str) -> list[ast.Assign]:
    return [n for n in ast.walk(関数) if isinstance(n, ast.Assign)
            and any(isinstance(t, ast.Name) and t.id == 名 for t in n.targets)]


def test_後へ回す所は止めを見る():
    まとめる = _関数("まとめる")
    止め = _代入(まとめる, "止めている")
    assert len(止め) == 1, "まとめる の 止めている は 1 か所で決める"
    人 = _代入(まとめる, "止めた人")
    assert len(人) == 1 and {"止まった", "_NO"} <= {n.id for n in ast.walk(人[0].value) if isinstance(n, ast.Name)}
    assert "止めた人" in {n.id for n in ast.walk(止め[0].value) if isinstance(n, ast.Name)}, ast.unparse(止め[0].value)
    for 名 in ("後に", "来月から"):
        代入 = _代入(まとめる, 名)
        assert 代入, f"まとめる に {名} の代入が無い"
        for a in 代入:
            assert any(isinstance(x, ast.Name) and x.id == "止めている" for x in ast.walk(a.value)), \
                f"{名} が止めを見ない: {ast.unparse(a.value)}"


def test_後での反映しないは後にの問いだけ():
    まとめる = _関数("まとめる")
    呼び = [n for n in ast.walk(まとめる) if isinstance(n, ast.IfExp)
            and any(isinstance(c, ast.Call) and getattr(c.func, "id", "") == "_反映しない振り分け" for c in ast.walk(n.body))]
    assert 呼び, "まとめる に 反映しない の振り分けを付ける所が無い"
    for n in 呼び:
        assert any(isinstance(x, ast.Name) and x.id == "後に" for x in ast.walk(n.test)), ast.unparse(n.test)


def test_止まった人は月次の返す鍵から読む():
    import 初期設定.設問 as 設問
    for 鍵 in ("外した人", "締まっていない人"):
        assert f'"{鍵}":' in 月次の字, f"月次が {鍵} を返さない"
        assert 設問._止まった人({鍵: [{"NO": "E1"}]}) == {"E1"}
    assert 設問._止まった人({}) == set()
    assert "止まった人=_止まった人(" in ast.unparse(_関数("_口")), "口が止まった人を まとめる へ渡さない"
    assert '"止めている"' not in 設問の字, "止めの印を種の欄に持たせない（束ねると落ちる）"


def test_止まった人の種は来月からの問いを出し直さない():
    import 初期設定.設問 as 設問
    import 初期設定.質問と回答 as 問答
    聞いた = _代入(_関数("まとめる"), "聞いた")
    assert 聞いた and all({"止めている", "_来月から効くと決まった問いか"} <= {getattr(n, "id", "") for n in ast.walk(a.value)}
                          for a in 聞いた)

    def 問い(*振り):
        return 問答.問い(鍵="Q", 顧客ID="", 聞いた支給月="2026-12", 聞いた日="", 文="", リンク="",
                       選択肢の振り分け={"x": [問答.振り分け(鍵="Q", 顧客ID="", 対象="E1", 反映先=r, 何を="", 値="", 効く月=m)
                                         for r, m in 振り]} if 振り else {})
    外す = 設問._来月から効くと決まった問いか
    assert not 外す(問い(), "2026-12"), "振り分けの無い開いた問いは出し直しに入る（新しい鍵で重ねて足さない）"
    assert not 外す(問い(("マスタ/社員", "")), "2026-12")
    assert not 外す(問い(("マスタ/社員", "2026-12")), "2026-12")
    assert not 外す(問い(("マスタ/社員", "2027-01"), ("マスタ/社員", "")), "2026-12")
    assert 外す(問い(("マスタ/社員", "2027-01")), "2026-12")
    assert 外す(問い(("マスタ/社員", "2027-01"), (問答.反映しない, "")), "2026-12")


def test_止まった人の反映しないだけの問いは差し戻す():
    まとめる = _関数("まとめる")
    当たる = [n for n in ast.walk(まとめる) if isinstance(n, ast.If)
            and "止めている" in {getattr(x, "id", "") for x in ast.walk(n.test)} and "反映しない" in ast.unparse(n.test)]
    assert 当たる, "止まった人の 反映しない だけの問いを差し戻す所が無い"
    assert any(isinstance(x, ast.Call) and ast.unparse(x.func) == "訳.append" for n in 当たる for x in ast.walk(n))
    assert all("s.get" not in ast.unparse(n) for n in 当たる), "訳の人は範囲で絞る前の 止めた人 で作る（絞った後の人は空になりうる）"


def test_月次の問いは止めと同じ道だけ():
    assert "関門" not in 月次の字
