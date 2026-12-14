"""締め（LLM）の代わり: 問い・前提・選択肢の文（設問._LLMの欄）を作り物で書いて 設問.まとめる を呼ぶ試験の補助。
パックは問いの文を書かない（締めが qa-html の形で書く）＝試験はこの作り物で LLM の役を埋める。"""
import sys
from pathlib import Path

根 = Path(__file__).resolve().parents[2]
for p in (根, 根 / "tests"):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))
import 質問と回答の作り物 as 作り物  # noqa: E402
from 初期設定 import 設問  # noqa: E402

# 殻が資料を開いて書く根拠（場所と原文）と AI の読み
_根拠 = {"根拠": [{"資料": "作り物の給与規程", "場所": "3 ページ 第 5 条", "原文": "賃金は毎月支払う"}],
        "読み": "規程にこの場合の決まりが無いと読みました。"}


def _例(s: dict) -> list[str]:
    """まとめる と同じ順（種 → 項目の辞書）で選択肢を引く。どちらにも無ければ作り物の 2 択。"""
    名 = 設問.問答._何の項目(str(s.get("何が無いか", "")).strip())
    for 元 in (s.get("答え方の例"), 設問.口.項目(名).get("答え方の例") if 名 else ""):
        例 = [w.strip().removesuffix("（推奨）") for w in str(元 or "").split("／") if w.strip()]
        if len(例) >= 2:
            return 例
    return ["作り物の答え", "作り物の別の答え"]


def LLMが書いた(s: dict, 根拠: dict | None = None, *, 後に: bool = False) -> dict:
    """作り物の締め（LLM）が書く欄（_LLMの欄）を種に足す。種か 根拠[何が無いか] に既にある欄は触らない。
    後に＝まだ起きていない場面（選択肢に 起きた時に確かめる を足す）。"""
    s = 作り物.締めの文({**_根拠, **s})
    根 = (根拠 or {}).get(str(s.get("何が無いか", "")).strip()) or {}
    x = dict(s)
    対象 = "作り物の対象"   # 対象は札だけ（問いの人は確認範囲から読む）
    for k, v in (("分かっている事", "作り物の分かっている事"), ("くわしく", "作り物のくわしく"), ("対象", 対象)):
        if not s.get(k) and not 根.get(k):
            x[k] = v
    例 = _例({**根, **s} if not s.get("答え方の例") and 根.get("答え方の例") else s)
    if 後に and 設問.問答.起きた時に確かめる not in 例:
        例 = [*例, 設問.問答.起きた時に確かめる]
    if 後に or not (s.get("答え方の例") or 根.get("答え方の例")):
        x["答え方の例"] = "／".join(例)
    変わる = dict(s.get("変わる事") or 根.get("変わる事") or {})
    x["変わる事"] = {**{w: f"作り物の{w}の時に変わる事" for w in 例}, **変わる}
    return x


def LLMでまとめる(呼ぶ, 種, **kw):
    """作り物の締めが欄を書いて まとめる を呼ぶ。「起きた時に確かめる」が無いと差し戻された種は書き足して呼び直す（締めの道）。"""
    種 = list(種)
    kw.setdefault("読んだ資料", [_根拠["根拠"][0]["資料"]])
    # 締めは問いの人の氏名を Drive の原本のマスタから引いて渡す（作り物の氏名＝NO から作る・実の氏名は置かない）
    kw.setdefault("名たち", {(n := str(p[-1] if isinstance(p, (list, tuple)) else p)): f"作り物の氏名{n}"
                            for s in 種 for p in s.get("人") or ()})   # 締めは殻が読んだ資料を開いて根拠を書く（根拠の資料は読んだ資料の中）
    m = 呼ぶ([LLMが書いた(s, kw.get("根拠")) for s in 種], **kw)
    後 = {d["何が無いか"] for d in m["差し戻し"] if 設問.問答.起きた時に確かめる in str(d.get("訳", ""))}
    後 |= {d["前"] for d in m.get("集まりへ直した") or () if d["何が無いか"] in 後}   # 集まりへ直した問いは元の種に書き足す
    if 後:
        m = 呼ぶ([LLMが書いた(s, kw.get("根拠"), 後に=str(s.get("何が無いか", "")).strip() in 後) for s in 種], **kw)
    return m
