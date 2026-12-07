"""扱いの表（R5）の読み口: 点検で落ちた値を、表の名（締め・計算）と項目と状態から、どう扱うか（扱い・止める単位）に引く。

表の正本は `芯/扱いの表.json`。形:
  {"版": 1, "状態": [...], "表": {<表の名>: {"既定": {<状態>: {"扱い", "止める単位"}}, "項目": {<項目名>: {<状態>: {既定と違う所だけ}}}}}}
- 扱いの語は 埋める・読み直す・戻す・確認・知らせる。埋まらない・合わない・直らない時は 問う（問うのは呼ぶ側＝表は語だけを持つ）。
  読み直す は 原本を問う へ進む（docs/設計/締めと計算.md の 足りない時は計算せず問いで止める）。
- 止める単位は 人（その人を止まったにする）か なし（止めない）。
- 表は値を持たない（どの値が正しいかは書かない）。項目の行は既定と違う時だけ書く。
- 芯は入口・出口の形を知らない（項目の名は字のまま受ける）。書いていない組は既定・知らない表の名と状態は ValueError。
"""
from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path

表の置き場 = Path(__file__).resolve().parent / "扱いの表.json"
扱いの語 = ("埋める", "読み直す", "戻す", "確認", "知らせる")
止める単位 = ("人", "なし")
行の鍵 = ("扱い", "止める単位")


def 形を照らす(表: dict) -> None:
    """表の形を照らし、外れていれば ValueError（読む時に 1 度。打ち間違いの語・状態で黙って既定へ落とさない）。"""
    if set(表) != {"版", "状態", "表"}:
        raise ValueError(f"扱いの表の鍵が 版・状態・表 でない: {sorted(表)}")
    状態たち = 表["状態"]
    if not isinstance(状態たち, list) or not 状態たち or len(set(状態たち)) != len(状態たち):
        raise ValueError("扱いの表の 状態 が重ならない名の並びでない")
    if not isinstance(表["表"], dict) or not 表["表"]:
        raise ValueError("扱いの表の 表 が空")
    for 名, 一枚 in 表["表"].items():
        if not isinstance(一枚, dict) or set(一枚) != {"既定", "項目"}:
            raise ValueError(f"表「{名}」の鍵が 既定・項目 でない")
        if set(一枚["既定"]) != set(状態たち):
            raise ValueError(f"表「{名}」の既定が状態の全部をちょうど持たない: {sorted(一枚['既定'])}")
        for 状態, 行 in 一枚["既定"].items():
            _行を照らす(行, f"表「{名}」の既定「{状態}」", 全部=True)
        if not isinstance(一枚["項目"], dict):
            raise ValueError(f"表「{名}」の 項目 が表でない")
        for 項目, 状態ごと in 一枚["項目"].items():
            if not isinstance(状態ごと, dict) or not 状態ごと:
                raise ValueError(f"表「{名}」の項目「{項目}」が空（既定と同じなら書かない）")
            外 = [s for s in 状態ごと if s not in 状態たち]
            if 外:
                raise ValueError(f"表「{名}」の項目「{項目}」に知らない状態: {外}")
            for 状態, 行 in 状態ごと.items():
                _行を照らす(行, f"表「{名}」の項目「{項目}」の「{状態}」", 全部=False)


def _行を照らす(行, どこ: str, 全部: bool) -> None:
    if not isinstance(行, dict) or not 行:
        raise ValueError(f"{どこ} が空")
    外 = [k for k in 行 if k not in 行の鍵]
    if 外 or (全部 and set(行) != set(行の鍵)):
        raise ValueError(f"{どこ} の鍵が 扱い・止める単位 でない: {sorted(行)}")
    if "扱い" in 行 and 行["扱い"] not in 扱いの語:
        raise ValueError(f"{どこ} の扱い「{行['扱い']}」が語（{'・'.join(扱いの語)}）の外")
    if "止める単位" in 行 and 行["止める単位"] not in 止める単位:
        raise ValueError(f"{どこ} の止める単位「{行['止める単位']}」が {'・'.join(止める単位)} の外")


@lru_cache(maxsize=1)
def 表() -> dict:
    t = json.loads(表の置き場.read_text(encoding="utf-8"))
    形を照らす(t)
    return t


def 状態たち() -> tuple[str, ...]:
    return tuple(表()["状態"])


def 表の名たち() -> tuple[str, ...]:
    return tuple(表()["表"])


def 引く(表の名: str, 項目: str | None, 状態: str) -> dict:
    """その表のその項目のその状態の扱い {"扱い", "止める単位"}。項目に書いていない組は既定（項目の行は既定に重ねる）。
    知らない表の名と状態は ValueError（返す dict は写し＝呼ぶ側が変えても表は変わらない）。"""
    t = 表()
    if 表の名 not in t["表"]:
        raise ValueError(f"知らない表の名「{表の名}」（表: {'・'.join(t['表'])}）")
    if 状態 not in t["状態"]:
        raise ValueError(f"知らない状態「{状態}」（状態: {'・'.join(t['状態'])}）")
    一枚 = t["表"][表の名]
    return {**一枚["既定"][状態], **(一枚["項目"].get(項目) or {}).get(状態, {})}
