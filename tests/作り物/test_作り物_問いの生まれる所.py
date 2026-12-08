"""問いの生まれる所の通し（v0.65・作り物の値だけ）: 問いの種はどこで生まれても 設問.まとめる に通し、確認ページの
出し直しと新しい問い → 新しい問いを書く の 1 本で 1_問い へ書く。

1. 法の線・その月だけの物・月を回した種（芯の法の線の赤）の種が、同じ形の 1_問い の行になる
   （状態 まだ聞いていない・前提が空でない・月ごと が在る。2 タブの本に 仕事 の列は無い）。
2. 答え済みの確認範囲の種は問いにならない（まとめる が閉じる）。
3. 本番のコード（tests の外）で 1_問い へ問いを足す呼び出しは、確認ページの 新しい問いを書く と 質問と回答 の中の足す口どうし
   だけ＝1 問ずつ足す口がほかに無い。"""
import ast
import sys
from pathlib import Path

根 = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(根))
from tests.確認ページ.test_確認ページ_出し直す import _置く, _空の格子, qa, 顧  # noqa: E402
from tests.初期設定.test_初期設定_設問 import (C, 作り物, _タブ, _月の種, _その月だけの物の問い, まとめる, 確認,  # noqa: E402
                                     設問)

支給月, 今日 = "2099.04支給", "2099-04-01"


def _種たち():
    法の線 = 設問.法の線の種(設問.法の線の点検(_タブ(会社の行=[("割増.休日の率", "1.25")]), C, 支給月), C)
    芯 = _月の種({"会社": C, "問い": {}, "法の線": [
        f"{C} 7: 赤: 部品の行「作り物の手当」を割増の基礎から除く訳が無い＝割増の単価に入れて仮に計算した［労基法 37 条 5 項・労基則 21 条］"]})
    return [*法の線, *芯, _その月だけの物の問い(支給月, C)]


def _書く(格, 行たち):
    """生まれる所のどこから来た問いの行も同じ 1 本（出し直しと新しい問い → 新しい問いを書く）で 1_問い へ書く。"""
    m = 確認.出し直しと新しい問い(qa.読む(格), 顧, 行たち)
    w = 確認.新しい問いを書く(qa.読む(格), 顧, [r for r in m["問い"] if r["問いの鍵"] in m["新しい鍵"]], "2099-04", 今日)
    return _置く(格, w["手順"]), w["問い"]


def test_生まれる所の種はまとめるから1本で書かれ_1_問いの行が同じ形にそろう():
    種 = _種たち()
    m = まとめる(種, 会社=C, 支給月=支給月, 今日=今日, 顧客ID=顧, 読んだ資料=["作り物の勤怠の原本", "作り物の給与規程"])
    assert m["差し戻し"] == [], m["差し戻し"]
    assert len(m["問い"]) >= 3
    格, 鍵 = _書く(_空の格子(), m["問い"])
    t = qa.読む(格)
    assert sorted(鍵) == sorted(r["問いの鍵"] for r in m["問い"])
    assert [q.鍵 for q in t.問いたち] == 鍵
    for q in t.問いたち:
        assert q.状態 == qa.まだ聞いていない and q.リンク == "", q
        assert q.前提 and qa.前提の空の外(q.鍵, q.前提) == [], q
        assert q.月ごと, q


# ---- 3. 1_問い へ問いを足す呼び出しは 1 本だけ ----
_足す口 = {"問いたちを足す", "問いを足す", "_問いを足す"}
_許す = {("確認ページ/確認ページ.py", "新しい問いを書く", "問いたちを足す"),
        ("初期設定/質問と回答.py", "問いたちを足す", "問いを足す"),
        ("初期設定/質問と回答.py", "問いを足す", "_問いを足す"),}


def _足す呼び出し():
    out = set()
    for p in 根.rglob("*.py"):
        rel = p.relative_to(根).as_posix()
        if rel.startswith(("tests/", ".")) or "/." in rel:
            continue
        木 = ast.parse(p.read_text(encoding="utf-8"))
        for f in ast.walk(木):
            if not isinstance(f, (ast.FunctionDef, ast.AsyncFunctionDef, ast.Module)):
                continue
            for n in ast.walk(f):
                if isinstance(n, ast.Call):
                    名 = n.func.attr if isinstance(n.func, ast.Attribute) else getattr(n.func, "id", "")
                    if 名 in _足す口:
                        out.add((rel, getattr(f, "name", "<module>"), 名))
    return out


def test_1_問いへ問いを足す呼び出しは新しい問いを書くの1本だけ():
    呼 = _足す呼び出し()
    # 関数の中の呼び出しは、その関数と外側の <module> の両方で見つかる＝module の行は関数の中に在る物を除いて見る
    関数の中 = {x for x in 呼 if x[1] != "<module>"}
    外 = {x for x in 関数の中 if x not in _許す}
    assert 外 == set(), f"1_問い へ問いを足す口を 新しい問いを書く の外から呼んでいる: {sorted(外)}"
    assert {x for x in 呼 if x[1] == "<module>"} <= {(r, "<module>", n) for r, _, n in 関数の中}, "module の直下で問いを足している"
    assert ("確認ページ/確認ページ.py", "新しい問いを書く", "問いたちを足す") in 呼
