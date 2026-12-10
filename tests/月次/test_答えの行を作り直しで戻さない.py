"""答えで決まった 2 次の行（確定した勤怠の 直した訳 に `問い:<鍵>`）を、1 次の作り直しが上書きしない形の照らし（作り物のデータは使わない）。

防ぐ故障: 答えは 月次/口.py の 答えを書く が確定した勤怠へ書く。そのあと原本を読み直して 確定した勤怠を作る を
回し直すと、要確認でない日は読んだままの行（直した訳 が空）で 2 次へ写るので、答えで決まった行が黙って読んだ値へ戻る。
戻さない所は 月次/口.py の _確定した勤怠を作る の 1 か所（閉じた日＝今の 2 次の行に 直した訳 が在り原本が替わっていない日 は、
訳の無い読み直しの行を 2 次へ書かない）。ここはその形が 2 次を書く前に在る事をコードの形で照らす。
"""
import ast
from pathlib import Path

根 = Path(__file__).resolve().parents[2]


def _関数(path: Path, 名: str) -> ast.FunctionDef:
    木 = ast.parse(path.read_text(encoding="utf-8"))
    return next(n for n in ast.walk(木) if isinstance(n, ast.FunctionDef) and n.name == 名)


def _代入の行(f: ast.FunctionDef, 名: str) -> list[int]:
    return [n.lineno for n in ast.walk(f) if isinstance(n, ast.Assign)
            for t in n.targets if isinstance(t, ast.Name) and t.id == 名]


def _二次を書く行(f: ast.FunctionDef) -> int:
    for n in ast.walk(f):
        if (isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute) and n.func.attr == "勤怠"
                and any(k.arg == "確定" and isinstance(k.value, ast.Constant) and k.value.value is True for k in n.keywords)):
            return n.lineno
    raise AssertionError("確定した勤怠を作る に 2 次（確定=True）を書く呼び出しが無い")


def test_閉じた日は2次を書く前に訳の無い読み直しの行から外す():
    f = _関数(根 / "月次" / "口.py", "_確定した勤怠を作る")
    src = ast.get_source_segment((根 / "月次" / "口.py").read_text(encoding="utf-8"), f)
    二 = _二次を書く行(f)
    [閉] = _代入の行(f, "閉じた")
    [戻] = _代入の行(f, "戻す")
    assert 閉 < 戻 < 二
    # 閉じた日は 今の 2 次の行の 直した訳 を見て、原本が替わった日は除く（替わった原本は読み直しが正しい）
    assert "今の二" in src and "替わった(今の二)" in src and "直した訳の列" in src
    # 戻す日は 日 と 区 の両方から外してから 2 次を書く（区間だけ読んだ値に戻る事も無い）
    日の外し = [n.lineno for n in ast.walk(f) if isinstance(n, ast.Assign) and any(
        isinstance(t, ast.Name) and t.id == "日" for t in n.targets) and "戻す" in ast.unparse(n.value)]
    区の外し = [n.lineno for n in ast.walk(f) if isinstance(n, ast.Assign) and any(
        isinstance(t, ast.Name) and t.id == "区" for t in n.targets) and "戻す" in ast.unparse(n.value)]
    assert 日の外し and 区の外し and max(日の外し + 区の外し) < 二


def test_日の答えを確定した勤怠へ書く道は1つ():
    """古い 3 タブの書き戻し（月次.答えを確定した勤怠へ）と 11_調べの記録 から日の答えを当てる道は畳んだ。確定した勤怠を作る は
    11 から答えを引かず、日の答えは LLM が 台帳へ書く.答えを書く手順 で確定した勤怠へ書く。2 次は 台帳へ書く.勤怠(確定=True) の 1 つで書く。"""
    木 = ast.parse((根 / "月次" / "__init__.py").read_text(encoding="utf-8"))
    assert not [n for n in ast.walk(木) if isinstance(n, ast.FunctionDef) and n.name == "答えを確定した勤怠へ"]
    f = _関数(根 / "月次" / "口.py", "_確定した勤怠を作る")
    呼ぶ = {n.func.attr for n in ast.walk(f) if isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute)}
    assert not {"日の答えを行へ当てる", "答えを確定した勤怠へ"} & 呼ぶ
    assert _二次を書く行(f)
