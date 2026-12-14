"""答えの書き戻しと締め直し（docs/設計/問いの輪.md ④・§5）の規律の照らし（作り物のデータ無し）。

- 答えは 11_調べの記録 とマスタへ戻る: 答えを書く手順 が 11 へ証拠の行を足し、マスタのタブへ値を書く（同じ 1 本の道）。
- 値が替わった人だけ締め直す: 締めた行を開くのは `_締めた行を開く` の 1 か所で、締めた には書かない（締め直すのは
  手順 9 締める が締めの照らしを通して行う）。開いた人は 締め直す人 で返り、口と 当てる がそのまま返す。
- 締めは問いで止めない: 締めの関所・勤怠・答えを書く手順 は 問い を受けない（締めは足りない物だけで決める）。
"""
import ast
import inspect
from pathlib import Path

from 月次 import 台帳へ書く, 締めの関所

根 = Path(__file__).resolve().parents[2]
台帳の源 = (根 / "月次" / "台帳へ書く.py").read_text(encoding="utf-8")
木 = ast.parse(台帳の源)


def _関数(名):
    return next(f for f in 木.body if isinstance(f, ast.FunctionDef) and f.name == 名)


def _呼ぶ名(f):
    out = set()
    for n in ast.walk(f):
        if isinstance(n, ast.Call):
            out.add(n.func.id if isinstance(n.func, ast.Name) else getattr(n.func, "attr", ""))
    return out


def test_締めと書く口は問いを受けない():
    for f in (締めの関所.締める, 締めの関所.足りない訳, 台帳へ書く.勤怠, 台帳へ書く.答えを書く手順):
        assert "問い" not in inspect.signature(f).parameters, f.__name__
    assert not hasattr(締めの関所, "締めの問いの宛て")


def test_答えは11とマスタへ戻る():
    呼ぶ = _呼ぶ名(_関数("答えを書く手順"))
    assert "足す手順" in 呼ぶ   # 11_調べの記録 へ証拠の行を足す
    assert {"_鍵の行へ書く", "_項目の行へ書く", "_人ごとの行へ書く"} <= 呼ぶ   # マスタのタブへ値を書く
    assert "勤怠" in 呼ぶ   # 日の答えは確定した勤怠へ書く 1 つの道


def test_締めた行を開くのは1か所で締めたには書かない():
    呼び手 = {f.name for f in 木.body if isinstance(f, ast.FunctionDef) and "_締めた行を開く" in _呼ぶ名(f)}
    assert 呼び手 == {"_締めた人を当て直す", "答えを書く手順"}, 呼び手
    # 締めた の字は比べる所にだけ現れる（締まった勤怠の行へ 締めた を書く道が無い）
    親 = {c: p for p in ast.walk(木) for c in ast.iter_child_nodes(p)}
    for n in ast.walk(木):
        if isinstance(n, ast.Attribute) and n.attr == "締めた" and getattr(n.value, "id", "") == "締めの関所":
            assert isinstance(親[n], ast.Compare), f"台帳へ書く.py:{n.lineno} が 締めた を比べる外で使う"
    開く = ast.get_source_segment(台帳の源, _関数("_締めた行を開く"))
    assert "締めの関所.開いた" in 開く and "締め直しの理由" in 開く


def test_値が替わった人だけを開き締め直す人で返す():
    答え = ast.get_source_segment(台帳の源, _関数("答えを書く手順"))
    assert "if 替わった and" in 答え   # マスタの値が替わった時だけ開く（同じ値の答えは締めを開かない）
    勤怠 = ast.get_source_segment(台帳の源, _関数("_締めた人を当て直す"))
    assert "if 替わった else" in 勤怠   # 日が本当に替わった人だけ
    for 名 in ("勤怠", "答えを書く手順"):
        assert '"締め直す人"' in ast.get_source_segment(台帳の源, _関数(名)), 名
    口 = (根 / "月次" / "口.py").read_text(encoding="utf-8")
    当てる = (根 / "月次" / "書く手順を当てる.py").read_text(encoding="utf-8")
    assert '"締め直す人"' in 口 and 'out["締め直す人"]' in 当てる


def test_締めた行の無い締まった勤怠は開かない():
    from 月次 import 勤怠の照らし
    頭 = [list(勤怠の照らし.締まった勤怠の列)]
    assert 台帳へ書く._締めた行を開く(頭, "C0", lambda NO, m: "理由", 台帳の名="") == ([], [], [])
    assert 台帳へ書く._締めた行を開く([], "C0", lambda NO, m: "理由", 台帳の名="") == ([], [], [])
