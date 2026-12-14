"""有給へ渡す人の値の読み口は 1 つで、「無い」は 芯/設定.無いか の 1 か所を通って置かない（字の照らし・作り物のデータ無し）。

マスタの照らし（芯/設定）は「無い」を答えとして受ける。有給の入力 が人の値を別の読み口で読むと、「無い」を
「読めない字」として 知らせ・足りない物 に入れ、2 つの読み口が割れる（人.退職日 の「無い」で起きた）。
"""
import ast
from pathlib import Path

根 = Path(__file__).resolve().parent.parent.parent
_木 = ast.parse((根 / "初期設定" / "入口の文脈.py").read_text(encoding="utf-8"))


def _関数(木, 名):
    return next(n for n in ast.walk(木) if isinstance(n, ast.FunctionDef) and n.name == 名)


def _字(n) -> str:
    return ast.unparse(n)


def test_無いは_芯の設定の無いかを写さず使う():
    # 「無い」の判定を入口の文脈に写さない（芯/設定 の 1 か所）: 無いか を自分で持たず、「無い」の字と比べない
    assert not any(isinstance(n, ast.FunctionDef) and n.name == "無いか" for n in ast.walk(_木))
    比べる = [_字(n) for n in ast.walk(_木) if isinstance(n, ast.Compare)
           and any(isinstance(m, ast.Constant) and m.value == "無い" for m in ast.walk(n))]
    assert 比べる == []
    assert "_設定の表.無いか" in {_字(n.func) for n in ast.walk(_木) if isinstance(n, ast.Call)}


def test_人の値は_置く_の1か所で読み_無いは知らせにも足りない物にも入れない():
    有給の入力 = _関数(_木, "有給の入力")
    置く = _関数(有給の入力, "置く")
    # 読み口は 置く だけ（前の そろえて置く のような 2 本目を置かない）
    assert [n.name for n in ast.walk(有給の入力) if isinstance(n, ast.FunctionDef)] == ["有給の入力", "置く"]
    # 置く の最初の文: 空 か「無い」（_設定の表.無いか）なら何もせず返す＝知らせ・足りない物 の append より前
    頭 = 置く.body[1]  # body[0] は docstring
    assert isinstance(頭, ast.If) and isinstance(頭.body[0], ast.Return) and 頭.body[0].value is None
    assert _字(頭.test) == "段.空(v) or _設定の表.無いか(v)"
    # p へ人の値を置くのは 置く の中だけ（ループで d/r の値を直に p へ入れない）
    外で置く = [n for n in ast.walk(有給の入力)
            if isinstance(n, ast.Assign) and any(_字(t).startswith("p[") for t in n.targets)
            and not any(n is m for m in ast.walk(置く))]
    assert [_字(n) for n in 外で置く] == ["p['出勤率が足りない付与日'] = 足りない[NO]"]
    # 人の値（人.入社日・人.退職日・有給の人の値・有給の始めの列・氏名）は全部 置く を通る
    呼ぶ = [_字(n) for n in ast.walk(有給の入力) if isinstance(n, ast.Call) and _字(n.func) == "置く"]
    assert any("有給の人の値" in _字(n) for n in ast.walk(有給の入力) if isinstance(n, ast.For)) and len(呼ぶ) == 4
    assert {"r.get('氏名')", "d.get(名)", "r.get(名)"} <= {a for c in 呼ぶ for a in [c.split(", ")[1]]}
