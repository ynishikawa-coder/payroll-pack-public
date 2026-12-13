"""問いをまとめる命令（`初期設定/設問をDriveで呼ぶ.py まとめる`）が中で月を回す決まりの照らし（形と源だけ・作り物のデータは使わない）。

1. 回した を入力で渡すと、Drive を開く前に止まる（ここが Drive の正本から月を回して足す＝窓が手で種を組まない）
2. 月を回す読み口は 出口.出す の 出す置き場へ・読んで回す を import で共有する（写さない・書く所は呼ばない）
3. 読んで回す（と 出す置き場へ）が赤なら、設問 の まとめる を呼ばずに止める（問いを作らない）
4. --回さない は締めの前だけ: 締めたかを 読んで回す と同じ読み口で照らし、締めの後なら まとめる を呼ばずに止める
5. 返りに「月を回したか」を必ず出す（回していない＝計算の問いをまだ作っていない事が窓に見える）
6. 回した時は返りに 回した の「調べに戻す」「足りない設定」を写す（種にしない LLM へ戻す物が窓に見える）
"""
import ast
import json
import subprocess
import sys
from pathlib import Path

根 = Path(__file__).resolve().parent.parent.parent
命令 = 根 / "初期設定" / "設問をDriveで呼ぶ.py"
木 = ast.parse(命令.read_text(encoding="utf-8"))


def _関数(名: str) -> ast.FunctionDef:
    return next(n for n in ast.walk(木) if isinstance(n, ast.FunctionDef) and n.name == 名)


def _呼ぶ名(n) -> set[str]:
    return {ast.unparse(c.func) for c in ast.walk(n) if isinstance(c, ast.Call)}


def test_回したを渡すと止まる():
    p = subprocess.run([sys.executable, str(命令), "まとめる", "--根", "x"],
                       input=json.dumps({"回した": {}}, ensure_ascii=False), capture_output=True, text=True)
    assert p.returncode == 2, p.stderr
    out = json.loads(p.stdout)
    assert any("回した は渡さない" in x for x in out["赤"]), out


def test_月を回す読み口は出すの物を共有する():
    呼ぶ = _呼ぶ名(_関数("月を回す")) | _呼ぶ名(_関数("_月の置き場"))
    assert {"_月の置き場", "出す口.出す置き場へ", "出す口.読んで回す"} <= 呼ぶ, 呼ぶ
    # 出口.出す から使う名は読む口だけ（書く所を呼ばない）
    使う = {n.attr for n in ast.walk(木) if isinstance(n, ast.Attribute)
           and isinstance(n.value, ast.Name) and n.value.id == "出す口"}
    assert 使う <= {"出す置き場へ", "読んで回す", "_締まった勤怠を読む", "マスタのタブを読む"}, 使う
    # 読んで回す は 置き場 の会社の字・月の回で呼ぶ
    c = next(c for c in ast.walk(_関数("月を回す")) if isinstance(c, ast.Call) and ast.unparse(c.func) == "出す口.読んで回す")
    assert ast.unparse(c.args[2]) == "置き場['会社']" and ast.unparse(c.args[4]) == "'月'", ast.unparse(c)
    # 回す関数の写しを置かない
    assert not {n.name for n in ast.walk(木) if isinstance(n, ast.FunctionDef)} & {"読んで回す", "出す置き場へ"}


def test_回して赤なら問いを作らずに止める():
    main = _関数("main")
    回す = next(n for n in ast.walk(main) if isinstance(n, ast.Call) and ast.unparse(n.func) == "月を回す")
    赤の枝 = [n for n in ast.walk(main) if isinstance(n, ast.If) and ast.unparse(n.test) == "赤"
             and n.lineno > 回す.lineno]
    assert 赤の枝, "月を回す の後に 赤 の枝が要る"
    枝 = 赤の枝[0]
    assert isinstance(枝.body[-1], ast.Return), ast.unparse(枝)
    assert "_口" not in ast.unparse(枝), "赤の枝で まとめる を呼ばない"
    まとめる = next(n for n in ast.walk(main) if isinstance(n, ast.Call) and ast.unparse(n.func) == "_設問()._口")
    assert まとめる.lineno > 枝.lineno, "赤で止める枝は まとめる を呼ぶ前"
    # 回した を入れるのは赤の枝を抜けた後だけ
    入れる = [n for n in ast.walk(main) if isinstance(n, ast.Assign)
            and any(ast.unparse(t) == "入力['回した']" for t in n.targets)]
    assert len(入れる) == 1 and 入れる[0].lineno > 枝.lineno
    # 月を回す の中でも、出す置き場へ が赤なら 読んで回す を呼ばず、赤なら回した物を返さない
    月 = _関数("月を回す")
    for n in ast.walk(月):
        if isinstance(n, ast.If) and ast.unparse(n.test) == "赤":
            r = n.body[-1]
            assert isinstance(r, ast.Return) and ast.unparse(r.value.elts[0]) == "{}", ast.unparse(n)


def _赤の枝の後に呼ぶ(main, 呼ぶ名: str) -> ast.If:
    呼 = next(n for n in ast.walk(main) if isinstance(n, ast.Call) and ast.unparse(n.func) == 呼ぶ名)
    枝 = min((n for n in ast.walk(main) if isinstance(n, ast.If) and ast.unparse(n.test) == "赤" and n.lineno > 呼.lineno),
            key=lambda n: n.lineno)
    assert isinstance(枝.body[-1], ast.Return) and "_口" not in ast.unparse(枝), ast.unparse(枝)
    まとめる = next(n for n in ast.walk(main) if isinstance(n, ast.Call) and ast.unparse(n.func) == "_設問()._口")
    assert まとめる.lineno > 枝.lineno
    return 枝


def test_回さないは締めの前だけ通す():
    main = _関数("main")
    分け = next(n for n in ast.walk(main) if isinstance(n, ast.If) and ast.unparse(n.test) == "a.回さない")
    assert "締めの後の訳" in _呼ぶ名(ast.Module(body=分け.body, type_ignores=[]))
    assert "月を回す" in _呼ぶ名(ast.Module(body=分け.orelse, type_ignores=[]))
    _赤の枝の後に呼ぶ(main, "締めの後の訳")
    # 締めたかは 読んで回す と同じ読み口（出す の 締まった勤怠 の読み・締めの関所の 締まった人）で決める＝別の照らしを足さない
    呼ぶ = _呼ぶ名(_関数("締めの後の訳"))
    assert {"_月の置き場", "出す口._締まった勤怠を読む", "関.締まった人"} <= 呼ぶ, 呼ぶ


def test_返りに月を回したかを出す():
    main = _関数("main")
    足す = [n for n in ast.walk(main) if isinstance(n, ast.Dict)
          and any(isinstance(k, ast.Constant) and k.value == "月を回したか" for k in n.keys)]
    assert len(足す) == 1, "まとめる の返りに 月を回したか を足す所が 1 つ要る"
    v = 足す[0].values[[getattr(k, "value", None) for k in 足す[0].keys].index("月を回したか")]
    assert ast.unparse(v) == "回していない if a.回さない else 回したと言う", ast.unparse(v)


def test_返りに調べに戻すと足りない設定を写す():
    # 窓は 月次.月を回す を呼ばない＝種にならない 調べに戻す・足りない設定 は まとめる の返りでしか見えない
    main = _関数("main")
    返り = next(n for n in ast.walk(main) if isinstance(n, ast.Dict)
              and any(isinstance(k, ast.Constant) and k.value == "月を回したか" for k in n.keys))
    写す = [n for n in ast.walk(main) if isinstance(n, ast.Dict)
          and {getattr(k, "value", None) for k in n.keys} == {"調べに戻す", "足りない設定"}]
    assert len(写す) == 1 and 写す[0].lineno < 返り.lineno
    for v in 写す[0].values:
        assert "入力['回した']" in ast.unparse(v), ast.unparse(v)
