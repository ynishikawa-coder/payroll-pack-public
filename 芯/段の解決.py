"""段の解決の芯: 段ごとの値を重ねて、その人に効く 1 つの値を出す（docs/設計/会社の決まり.md §1.1）。

段は 法律 → 事務所 → 会社 → 勤務の型 → 人 の順に細かくなり、細かい方が勝つ。どの項目もどの段に書いてよい
（初期設定/項目.json の 段 は書く所の手引きで、読む段を絞らない）。法律の段は芯/計算 の 法の線 が持つ＝ここは
事務所から人までを重ねる。Drive のタブを読むのは殻（初期設定/段の解決.py）で、ここは読んだ値を受けて重ねるだけ
（標準の道具と芯だけを使う）。
"""
from __future__ import annotations

段の狭い順 = ("人", "勤務の型", "会社", "事務所")   # 細かい方が勝つ（段で引く・段で重ねる＝`解く` の 決まり の重ね方の正本）


def 空(v) -> bool:
    return v is None or (isinstance(v, str) and not v.strip())


def 人の型(書いた型, 型の名たち) -> str | None:
    """その人の勤務の型の名（型の決め方の正本＝解く・質問と回答 がここを呼ぶ）。社員の 勤務の型 に書いた名が
    在ればそれ。空なら会社の型が 1 つだけの時その型・型の無い会社は ""。空で型が 2 つ以上なら決まらない＝None。"""
    書いた = "" if 書いた型 is None else str(書いた型).strip()
    if 書いた:
        return 書いた
    名たち = list(dict.fromkeys(型の名たち))
    if len(名たち) == 1:
        return 名たち[0]
    return "" if not 名たち else None


def 段で引く(名: str, 段の値: dict[str, dict], 辞書: dict | None = None) -> object | None:
    """名 の値を、渡した段から細かい順に引く（空でない最初の値・無ければ None）。どの段の値も読む。
    辞書（項目の辞書）を渡せば、辞書に無い名は止める（打ち間違いの名で黙って None にしない）。"""
    if 辞書 is not None and 名 not in 辞書:
        raise ValueError(f"「{名}」が初期設定/項目.json に無い（段で引けない）")
    外 = [d for d in 段の値 if d not in 段の狭い順]
    if 外:
        raise ValueError(f"知らない段「{'・'.join(外)}」からは引けない（段: {'・'.join(段の狭い順)}）")
    for d in 段の狭い順:
        v = (段の値.get(d) or {}).get(名)
        if not 空(v):
            return v
    return None


def 段で重ねる(段の値: dict[str, dict]) -> dict:
    """段ごとの値（{段: {名: 値}}）を広い段から細かい段へ重ねた 1 つの値（細かい方が勝つ・順は 段の狭い順 の 1 か所）。
    渡した段だけを重ねる。知らない段の名は止める（重ね方を写さない）。"""
    外 = [d for d in 段の値 if d not in 段の狭い順]
    if 外:
        raise ValueError(f"知らない段「{'・'.join(外)}」は重ねられない（段: {'・'.join(段の狭い順)}）")
    out: dict = {}
    for d in reversed(段の狭い順):
        out.update(段の値.get(d) or {})
    return out
