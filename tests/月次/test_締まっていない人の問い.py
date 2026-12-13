"""締まっていない人の止めに問いが結ばれる形の照らし（作り物のデータを使わず、コードの形だけを見る）。"""
import ast
import pathlib

from 初期設定 import 型の口 as 口
import 月次

根 = pathlib.Path(__file__).resolve().parents[2]
源 = (根 / "月次" / "__init__.py").read_text(encoding="utf-8")
木 = ast.parse(源)


def _関数(名):
    return next(n for n in ast.walk(木) if isinstance(n, ast.FunctionDef) and n.name == 名)


def test_締まっていない人は止まりの訳だけを返す():
    本体 = ast.unparse(_関数("_締まっていない人"))
    assert "_締まっていない人の止まり(" in 本体


def test_止まりの枝はどれも問いと答え方と置き場を持つ():
    for n in ast.walk(_関数("_締まっていない人の止まり")):
        if isinstance(n, ast.Dict) and any(isinstance(k, ast.Constant) and k.value == "訳" for k in n.keys):
            鍵 = {k.value for k in n.keys if isinstance(k, ast.Constant)}
            assert {"訳", "何が無いか", "問い", "答え方の例", "反映先"} <= 鍵, 鍵


def test_締めの仮の問いを空にしない():
    for n in ast.walk(_関数("_回す")):
        if isinstance(n, ast.Dict):
            for k, v in zip(n.keys, n.values):
                if isinstance(k, ast.Constant) and k.value == "問い" and any(
                        isinstance(k2, ast.Constant) and k2.value == "変わる項目" for k2 in n.keys):
                    assert not (isinstance(v, ast.Constant) and v.value == ""), "締めの仮の 問い が空"


def test_答えの置き場は反映先として読める():
    for 先 in (月次._確定した勤怠の先, 月次._締まった勤怠の先, 月次._その月だけの指示の先, 月次._区分の先):
        assert 口.反映先の字たち(先), 先


def test_締まっていない人の行は締めの止めの行からだけ組む():
    # 締めの止め を回す内包は、その行（q）の外の NO を読まない（外の NO は回しの途中の名で、無い時は落ちる）
    for n in ast.walk(_関数("_回す")):
        if isinstance(n, (ast.ListComp, ast.DictComp, ast.SetComp, ast.GeneratorExp)) and any(
                isinstance(g.iter, ast.Name) and g.iter.id == "締めの止め" for g in n.generators):
            縛る = {t.id for g in n.generators for t in ast.walk(g.target) if isinstance(t, ast.Name)}
            読む = {x.id for x in ast.walk(n) if isinstance(x, ast.Name) and isinstance(x.ctx, ast.Load)}
            assert "NO" not in 読む - 縛る, ast.unparse(n)
