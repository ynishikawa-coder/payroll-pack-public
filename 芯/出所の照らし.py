"""出所の照らし（引用の照らし）: 調べの記録の 出所.原文 が、その資料の字の中に本当に在るかを見る。

空白と改行の違いは比べない（半角・全角の空白・タブ・改行を全部除いて比べる＝資料の折り返しや字間で外れにしない）。
それ以外の字（全角半角・句読点）は比べる＝揺れを吸って別の字を在るとしない。空の原文は照らせない＝在るとしない。
資料をどこから読むか（入口の形）は知らない＝読んだ字を受けるだけ。
"""
from __future__ import annotations

import re

_空白 = re.compile(r"\s+")   # str の \s は全角の空白・改行・タブを含む


def _詰める(字: str) -> str:
    return _空白.sub("", 字)


def 原文が在るか(原文: str, 資料の字: str) -> bool:
    if not isinstance(原文, str) or not isinstance(資料の字, str):
        raise ValueError("原文と資料の字は字で渡す")
    詰めた = _詰める(原文)
    return bool(詰めた) and 詰めた in _詰める(資料の字)
