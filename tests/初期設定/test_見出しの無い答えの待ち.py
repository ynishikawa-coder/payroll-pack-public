"""見出しの無い答え（分からない・その他）は振り分けに残らず止まる試験と、止まりを 出す が数える試験。
値は全部作り物（顧客 C900・社員 E01・鍵 Q1…）。"""
import json
import sys
from pathlib import Path

import pytest

根 = Path(__file__).resolve().parents[2]
if str(根) not in sys.path:
    sys.path.insert(0, str(根))
from 初期設定 import 質問と回答 as qa  # noqa: E402
from 初期設定 import _書く口の証 as _証  # noqa: E402
import 月次  # noqa: E402


def _読んだ(実物):
    """試験の作り物の実物に、Drive から読んだ道（月次/月の根拠.実物を読む）が付けるのと同じ読んだ証を付ける。"""
    return {**実物, qa.読んだ証: _証.出す(qa.実物の証の用途, qa.実物の字(実物))}


問い頭, 答え頭, 振り頭 = qa.見出し("問い"), qa.見出し("答え"), qa.見出し("振り分け")
顧, 月 = "C900", "2099-01"
_列 = "社保.標準報酬"
_前提 = json.dumps({"場所": "作り物の資料：1 ページ", "AIの読み": "作り物の読み"}, ensure_ascii=False)


def _行(頭, **値):
    return [値.get(k, "") for k in 頭]


def _表(問いたち, 振り分けたち=()):
    """問いたち: (鍵, 状態) の並び。振り分けたち: (鍵, 対象, 反映先, 何を, 値) の並び → 読んだ表（行の番号つき）。"""
    問い = [問い頭] + [_行(問い頭, 問いの鍵=k, 顧客ID=顧, 聞いた支給月=月, 聞いた日="2099-01-05", 問いの文=f"作り物の問い {k}",
                         確認ページへのリンク="確認/作り物.html", 状態=s, 仕事="締め", 前提=_前提) for k, s in 問いたち]
    振り = [振り頭] + [_行(振り頭, 問いの鍵=k, 顧客ID=顧, 対象=t, 反映先=先, 何を=何, 値=v) for k, t, 先, 何, v in 振り分けたち]
    return qa.読む({"1_問い": 問い, "2_答え": [答え頭], "3_振り分け": 振り})


def _書いた値(手順, タブ="3_振り分け"):
    return [x for x in 手順 if x.get("タブ") == タブ]


# ---- 振り分けを書く は見出しの無い値を書かない ----
@pytest.mark.parametrize("先, 値", [("マスタ/社員", "分からない"), ("マスタ/社員", "その他")])
def test_振り分けを書くは見出しの無い値を止めて確認ページの出し直しを言う(先, 値):
    with pytest.raises(ValueError, match="確認ページの出し直し"):
        qa._振り分けを書く([qa.振り分け("Q1", 顧, "E01", 先, _列, 値)])


# ---- 出す は止まりを 待ち の欄で数える ----
def test_出すは止まりを待ちとして数える():
    import importlib.util
    spec = importlib.util.spec_from_file_location("出す_待ちの試験", 根 / "出口" / "出す.py")
    出す = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(出す)
    out = 出す._止まりを返す({"止まり": [{"待ち": qa.事務所待ち}, {"待ち": qa.事務所待ち}, {}]})
    assert out["止まりの数"] == {"事務所待ち": 2, "待ちでない": 1}
    assert "止まりの数" not in 出す._止まりを返す({"止まり": []})



# ---- 2 つの道（振り分けを書く・書く手順を当てる の照らし）で、同じ行が同じ訳で止まる ----
@pytest.mark.parametrize("先, 何, 値", [(qa.反映しない, "", "分からない"), (qa.反映しない, "", "その他"),
                                    ("マスタ/社員", _列, "分からない")])
def test_見出しの無い値は手で組んだ行を足すでも振り分けを書くと同じ訳で止まる(先, 何, 値):
    f = qa.振り分け("Q1", 顧, "E01", 先, 何, 値)
    with pytest.raises(ValueError) as e:
        qa._振り分けを書く([f])
    後 = [振り頭, qa._行の値("振り分け", f)]
    外 = qa.書いた後の表の外の訳(qa.ファイル(), "3_振り分け", [], 後, ())
    assert 外 and str(e.value) in 外[0]   # 書いた後の照らしは「どこ: 訳」＝訳は振り分けを書く と同じ


def test_出すは聞いている問いの止まりを事務所待ちとして数える():
    """聞いている問いの止まり（止まりを集める が付ける 事務所待ち）を 出す の 止まりの数 が数える。"""
    import importlib.util
    from types import SimpleNamespace
    spec = importlib.util.spec_from_file_location("出す_聞いている問いの待ちの試験", 根 / "出口" / "出す.py")
    出す = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(出す)
    問 = lambda 鍵: {"鍵": 鍵, "顧客ID": 顧, "聞いた支給月": "", "状態": qa.聞いている, "文": "作り物の問い",  # noqa: E731
                    "選択肢の振り分け": {}}
    t = SimpleNamespace(問いたち=[問("Q1"), 問("Q2")], 答えたち=[], 振り分けたち=[])
    r = 月次.止まりを集める(t, 顧, 月)
    assert 出す._止まりを返す(r)["止まりの数"] == {"事務所待ち": 2, "待ちでない": 0}


# ---- 済の行かは 足す側・選ぶ側・照らす側 が同じ 1 つの正本で決める（反映した日だけが在る行も済） ----


def test_済の行かは足す側_選ぶ側_照らす側の1つの正本():
    assert qa._済の行か(True, "") and qa._済の行か(False, "2099-02-01") and qa._済の行か("済", "") and qa._済の行か("", " 2099-02-01 ")
    assert not qa._済の行か(False, "") and not qa._済の行か("", "  ") and not qa._済の行か(None, None)
    # 反映済み の「済」でない字は、表の字で受けても真偽で受けても まだ（読む口の決まりと 1 つ）
    for 字 in ("まだ", "未", "済み", " 済 x"):
        assert not qa._済の行か(字, "") and not qa._反映済みか(字) and qa.行で受ける("振り分け", {"反映済み": 字}).反映済み is False
    assert qa._済の行か(" 済 ", "")


