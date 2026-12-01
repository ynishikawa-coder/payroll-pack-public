"""回帰の見張り: 始める・集める の口（段 5 P5・台帳 1-1・4-002-5・4-NCR-3・2D-1・3B-5）。値は作り物だけ。

- 口-a（1-1）: 決まりを集める.py を命令で打てる（標準入力の JSON → 標準出力の JSON・始める.py と同じ口）
- 口-b（4-002-5）: 既にある（質問と回答の 3 タブ）を 標準入力の JSON（{問いたち, 答えたち, 振り分けたち} の行の dict の並び）で渡せる。
  行だけの並び（形の違う JSON）は Traceback でなく 止めた訳 で止まる
- 口-c（4-002-5）: 既にある問いの鍵と新しい問いの鍵が重ならない
- 口-d（4-NCR-3）: 時間.暦 の JSON のセルの字を 集める の値の照らしが読む（入口と同じ 段.値を読む を通る）
- 口-e（2D-1・3B-5）: 1_問い の行（問いの記録・8 列）を確認ページの 作る に渡すと、前提の列の赤の並びでなく
  「問いの行は 質問と回答.問いの行 で組む」の 1 つの赤で止まる。README の 呼び口 は コードの鍵（問い）と同じ名
"""
import json
import subprocess
import sys
from pathlib import Path

根 = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(根 / "tests"))
sys.path.insert(0, str(根))
sys.path.insert(0, str(根 / "初期設定"))
import 始める入力の作り物 as 始める入力  # noqa: E402
import 決まりを集める as 集  # noqa: E402
import 入口の文脈 as 入口  # noqa: E402

問いの行 = {"問いの鍵": "Q1", "顧客ID": "001", "聞いた支給月": "2099-03", "聞いた日": "2099-02-01",
          "問いの文": "作り物の問い", "確認ページへのリンク": "", "状態": "聞いている", "月ごと": ""}


def _打つ(道: str, 入力: dict, *引数: str):
    p = subprocess.run([sys.executable, str(根 / 道), *引数], input=json.dumps(入力, ensure_ascii=False),
                       capture_output=True, text=True)
    return p.returncode, p.stdout, p.stderr


def test_口a_決まりを集めるを命令で打てる():
    code, out, err = _打つ("初期設定/決まりを集める.py", 始める入力.入力())
    assert code == 0, err[-600:]
    r = json.loads(out)
    assert "止める" in r and "止めた訳" in r


def test_口b_既にあるを標準入力のJSONで渡せる():
    既に = {"問いたち": [問いの行], "答えたち": [], "振り分けたち": []}
    for 道 in ("初期設定/始める.py", "初期設定/決まりを集める.py"):
        code, out, err = _打つ(道, 始める入力.入力(既にある=既に))
        assert code == 0, err[-600:]
        訳 = json.loads(out).get("止めた訳", [])
        assert not [x for x in 訳 if "既にある" in x], 訳


def test_口b_行だけの並びはTracebackでなく止めた訳():
    for 道 in ("初期設定/始める.py", "初期設定/決まりを集める.py"):
        code, out, err = _打つ(道, 始める入力.入力(既にある=[問いの行]))
        assert "Traceback" not in err, err[-600:]
        r = json.loads(out)
        assert r["止める"] and [x for x in r["止めた訳"] if "既にある" in x], r.get("止めた訳")


def test_口c_新しい問いの鍵は既にある鍵と重ならない():

    import 質問と回答 as 問答
    既に = 問答.表で受ける({"問いたち": [問いの行], "答えたち": [], "振り分けたち": []})
    assert [q.鍵 for q in 既に.問いたち] == ["Q1"]
    鍵 = 問答.鍵たちを振る(既に, 2)
    assert "Q1" not in 鍵 and len(set(鍵)) == 2



def test_口d_時間暦のJSONのセルを集めるが読む():
    セル = '{"シフト": "勤務した日"}'
    知らせ: list = []
    assert 入口._暦の値(セル, "作り物", 知らせ) == {"シフト": "勤務した日"} and 知らせ == []
    assert 集._値の誤り("時間.暦", セル) is None
    assert 集._値の誤り("時間.暦", '{"シフト": ') is not None   # 崩れた JSON は読めない


def test_口e_1_問いの行は作るが1つの赤で止める():
    import importlib.util
    s = importlib.util.spec_from_file_location("確認ページ_試験", 根 / "確認ページ" / "確認ページ.py")
    m = importlib.util.module_from_spec(s)
    sys.modules["確認ページ_試験"] = m
    s.loader.exec_module(m)
    赤 = m.問いの検査([dict(問いの行)])
    assert len(赤) == 1 and "質問と回答.問いの行" in 赤[0], 赤


def test_口e_READMEは作るの問いを1_問いから読み直せると書かず貼り戻しの鍵はコードと同じ():
    字 = (根 / "確認ページ" / "README.md").read_text(encoding="utf-8")
    assert "シートから読み直した字のままでよい" not in 字
    行 = next(x for x in 字.splitlines() if x.startswith("| `貼り戻し` |"))
    assert "`問いの行たち`" not in 行 and "`問い`" in 行


def test_口b_既にあるが無い時の止め字は_受ける形を全部言う():
    """台帳 5P5-1。前: 始める._鍵を振る（今は _既にある）の止め字と説明が「質問と回答.読む の戻りか []」だけを言い、受ける dict の形
    {問いたち, 答えたち, 振り分けたち} を言わなかった（受ける形を幾つもの所に写していた）。
    今: 受ける形の字は 質問と回答.既にあるの形 の 1 か所（表で受ける の _表の鍵 から作る）で、止め字・入力の一覧が皆それを引く。"""
    import pytest
    import 始める
    import 質問と回答 as 問答
    for k in ("問いたち", "答えたち", "振り分けたち", "[]", "質問と回答.読む"):
        assert k in 問答.既にあるの形, 問答.既にあるの形
    with pytest.raises(ValueError) as e:
        始める._既にある({})
    assert 問答.既にあるの形 in str(e.value), str(e.value)
    assert "表で受ける" in 始める._既にある.__doc__
    with pytest.raises(ValueError) as e:
        問答.表で受ける([問いの行])
    assert 問答.既にあるの形 in str(e.value), str(e.value)
    assert [x for x in 集.入力たち if x["名"] == "既にある"][0]["出所"].count(問答.既にあるの形) == 1
