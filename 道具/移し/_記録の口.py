"""移しの道具が 9_履歴 の記録を、書く前に置き・終わりに書き換えた口。移しの道具と書く前の控えは畳んだ＝今は呼ぶ物が無い（畳むのは別の直し・docs/設計/Drive の型.md §12「書く前の控えは畳んだ」）。

  - 始める: 控えの直後・最初の書きの前に、控えの名を持つ記録を 事務所の根/9_履歴/<頭><YYYY-MM-DD_HHMMSS>.json へ 状態 当て中 で置く。
    置けなければ呼ぶ側は何も書かずに止める（記録の無い書きをしない）。
  - 終える: 同じ file を終わりの数と状態（済んだ／止まった）で書き換える（名・親は変えない・新しい file を作らない）。
プロセスが殺されても、控えの名を持つ記録が 9_履歴 に残る（人が記録を手で置かない）。表の命令は import しない（tests/test_骨.py）。
"""
from __future__ import annotations

import json
from datetime import datetime, timedelta

from 初期設定 import 型の口
from drive口 import 置き場 as 置き場の口

当て中 = "当て中（終わりの記録が無い＝途中で落ちたか止められた。当てた数は数えていない。控えはこの記録の 控え）"
済んだ = "済んだ"
from 芯.計算.形 import 止まった  # noqa: E402  状態の語の正本は 芯/計算/形


def 控えの名たち(記録: dict) -> list[str]:
    """記録の 控え を名の並びで読む 1 つの口。部品の記録は控えの名を 1 つ（字）か並びで持つ（Drive の型.md §12「書く前の控えは畳んだ」）。
    字を 1 字ずつ回さない（字 1 つの記録の控えを取りこぼさない）。"""
    控え = 記録.get("控え")
    if isinstance(控え, str):
        return [控え] if 控え else []
    if isinstance(控え, (list, tuple)):
        return [n for n in 控え if isinstance(n, str) and n]
    return []


def 中身(記録: dict) -> bytes:
    return json.dumps(記録, ensure_ascii=False, indent=1).encode("utf-8")


def 空いた時(口, 根id: str, 今: datetime, 頭: str, 控える名前: list[str]) -> datetime:
    """連続適用・再開の控えと記録を使い回さない。既存の名と重なる秒だけ進める（待たない）。"""
    履歴 = 口.名で引く(根id, 型の口.名("履歴"))
    名たち = {x["name"] for x in 口.子を並べる(履歴["id"])} if 履歴 else set()
    時 = 今.replace(microsecond=0)
    while (f"{頭}{時:%Y-%m-%d_%H%M%S}.json" in 名たち
           or any(置き場の口.控えの名(名, 時) in 名たち for 名 in 控える名前)):
        時 += timedelta(seconds=1)
    return 時


def 始める(口, 根id: str, 頭: str, 記録: dict, 今: datetime) -> tuple[str, str]:
    """記録を 状態 当て中 で 9_履歴 に置く（無ければ 9_履歴 を作る）→ (file の名, file id)。"""
    名 = 型の口.名("履歴")
    在る = 口.名で引く(根id, 名)
    親 = 在る["id"] if 在る else 口.フォルダを作る(根id, 名)
    file名 = f"{頭}{今:%Y-%m-%d_%H%M%S}.json"
    return file名, 口.ファイルを置く(親, file名, 中身({**記録, "状態": 当て中}), "application/json")


def 終える(口, fid: str, 記録: dict, 状態: str) -> None:
    """始めた記録を、終わりの数と状態で書き換える。"""
    口.ファイルを書き換える(fid, 中身({**記録, "状態": 状態}))
