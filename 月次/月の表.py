#!/usr/bin/env python3
"""月の表 — 管理表「月の表」（1_月の表）を Drive で読み、段の 済んだ日・止まり を当てる口（書く手順は 管理表/管理表.py の 済んだ日・止まり が組む）。

月の表は 顧客ID×支給年月（6 桁）×回（月・賞与）の 1 行に、段①〜⑥の 済んだ日（8 桁）と 止まり・止まりの訳 を持つ。
段の 済んだ日 を書く道具は段ごとに 1 つ（管理表.段を書く道具）・止まり を書くのは 月次/段の関所.py だけ。
Drive の口を持つ道具（出口/出す.py＝④〔--締める〕・⑤〔計算の後〕・⑥〔出した後〕、月次/段の関所.py＝止まり・前の形を外す）はここの
済んだ日を書く・止まりを書く・前の形を外す を呼ぶ。
Drive の口を持たない純な道具（届いた物＝①・確認ページ＝②・答えの書き戻し＝③）は 頼み（`する: 月の表の済んだ日`）を
書く手順に入れ、月次/書く手順を当てる.py がそれをここの 済んだ日を書く で当てる（月の表へ直に 値を書く・行を足す は当てない）。
"""
from __future__ import annotations

import argparse
import re
import sys
from datetime import date
from pathlib import Path

根の場所 = Path(__file__).resolve().parents[1]
if str(根の場所) not in sys.path:
    sys.path.insert(0, str(根の場所))

from 管理表 import 管理表 as 表  # noqa: E402
from 芯 import 支給月の字  # noqa: E402

頼みのする = "月の表の済んだ日"
回の名 = {"給与": "月", "月": "月", "賞与": "賞与"}


def 支給年月(v) -> str:
    """命令の支給月（6 桁・`YYYY-MM`・`YYYY.MM支給` の読める字）→ 6 桁の YYYYMM。読めない字は 拒む。"""
    x = 支給月の字.読む(v)
    if x is None:
        raise 表.拒む(f"支給年月 {v!r} が読めない（6 桁の YYYYMM で渡す・例 202611）")
    return 支給月の字.字にする(*x, "年月")


class _前の名の字(str):
    """前の名 `--支給月` で渡された字の印（引数の支給年月 が止める）。"""


class _前の名(argparse.Action):
    def __call__(self, parser, namespace, values, option_string=None):
        setattr(namespace, self.dest, _前の名の字(values))


def 支給年月の引数(ap, *, required: bool = True, help: str = "") -> None:
    """命令の月の引数の 1 か所: `--支給年月`（6 桁の YYYYMM）。前の名 `--支給月` は受けて印を付け、`引数の支給年月` が正しい形を見せて止める。
    字は呼ぶ側が `引数の支給年月`（6 桁だけ・前の名と前の字 YYYY-MM・YYYY.MM支給 は 拒む）で読み、命令の終わりの値と赤で止める
    （argparse で止めると命令の赤の形が崩れる）。月の引数を持つ命令はここを通す（tests/作り物/test_作り物_月の引数は6桁.py が見る）。"""
    g = ap.add_mutually_exclusive_group(required=required)
    g.add_argument("--支給年月", dest="支給年月", help=help or "6 桁の YYYYMM（例 202611）")
    g.add_argument("--支給月", dest="支給年月", action=_前の名, help=argparse.SUPPRESS)


def 引数の支給年月(v) -> str:
    """命令の引数の月 → 6 桁の YYYYMM。6 桁の YYYYMM だけ通し、前の名 `--支給月`・前の字（YYYY-MM・YYYY.MM支給）は正しい形を見せて 拒む。"""
    if isinstance(v, _前の名の字):
        raise 表.拒む(f"前の名 --支給月 は止めた。--支給年月 YYYYMM（例 202611）で渡す（渡した字 {str(v)!r}）")
    if not re.fullmatch(r"\d{6}", str(v or "").strip()):
        raise 表.拒む(f"--支給年月 は 6 桁の YYYYMM（例 202611）で渡す（渡した字 {v!r}・前の字 YYYY-MM・YYYY.MM支給 は止めた）")
    return 支給年月(str(v).strip())


def 回(v) -> str:
    return 表.回(回の名.get(str(v or "").strip(), v))


def 今日() -> str:
    return date.today().strftime("%Y%m%d")


def 頼み(段: str, 支給年月の字, 回の字, *, 対象年月=None) -> dict:
    """純な道具が書く手順に入れる 済んだ日 の頼み（当てるのは 月次/書く手順を当てる.py）。段は 管理表.段たち の 1 つ。"""
    if 段 not in 表.段たち:
        raise 表.拒む(f"段 {段!r} は {'・'.join(表.段たち)} のどれか")
    x = {"する": 頼みのする, "段": 段, "支給年月": 支給年月(支給年月の字), "回": 回(回の字)}
    if 対象年月:
        x["対象年月"] = 支給年月(対象年月)
    return x


def _置き場の入力(置き場: dict, 今の値: list) -> dict:
    return {"今の値": 今の値, "会社の一覧": 置き場.get("会社の一覧の格子"), "受け持つ組": str(置き場.get("組") or ""),
            表.顧客ID: str(置き場.get("顧客ID") or "").strip()}


def _読む(口, 置き場: dict) -> list:
    from 出口 import 出す as 出
    return 出._管理表を読む(口, 置き場, 表.月の表)


def 行を読む(口, 置き場: dict, 支給年月の字, 回の字) -> dict | None:
    """月の表のこの会社（置き場の顧客ID）×支給年月×回 の行（無ければ None）。"""
    今の値 = _読む(口, 置き場)
    鍵 = {表.顧客ID: str(置き場.get("顧客ID") or "").strip(), "支給年月": 支給年月(支給年月の字), "回": 回(回の字)}
    行たち = 表.行の辞書(表.月の表, 今の値)
    i = 表._探す(表.月の表, 行たち, 鍵)
    return None if i is None else 行たち[i]


def _当てる(口, 置き場: dict, 手順: list) -> list:
    if 手順:
        from 出口 import 出す as 出
        出.管理表へ当てる(口, 置き場[出._管理表の鍵()], 手順)
    return 手順


def 済んだ日を書く(口, 置き場: dict, 支給年月の字, 回の字, 段: str, *, 今日の字: str | None = None, 対象年月=None) -> list:
    """月の表のその段の 済んだ日 を書く（済んだ日が在れば書き直さない・前の形で済み の行は書かない）。返り: 当てた手順。"""
    入力 = {**_置き場の入力(置き場, _読む(口, 置き場)), "支給年月": 支給年月(支給年月の字), "回": 回(回の字), "段": 段,
          "今日": 今日の字 or 今日()}
    if 対象年月:
        入力["対象年月"] = 支給年月(対象年月)
    return _当てる(口, 置き場, 表.済んだ日(入力))


def 頼みを当てる(口, 置き場: dict, x: dict, *, 今日の字: str | None = None) -> list:
    """書く手順の 頼み（する: 月の表の済んだ日）→ 済んだ日を書く。"""
    return 済んだ日を書く(口, 置き場, x.get("支給年月"), x.get("回"), str(x.get("段") or ""), 今日の字=今日の字,
                     対象年月=x.get("対象年月"))


def 止まりを書く(口, 置き場: dict, 支給年月の字, 回の字, 止まり: str, 訳: str = "", *, 今日の字: str | None = None) -> list:
    """月の表の 止まり・止まりの訳 を書く（段の関所だけが呼ぶ・空の 止まり は外す）。返り: 当てた手順。"""
    入力 = {**_置き場の入力(置き場, _読む(口, 置き場)), "支給年月": 支給年月(支給年月の字), "回": 回(回の字),
          "止まり": 止まり, "止まりの訳": 訳, "今日": 今日の字 or 今日()}
    return _当てる(口, 置き場, 表.止まり(入力))


def 前の形を外す(口, 置き場: dict, 支給年月の字, 回の字, *, 今日の字: str | None = None) -> tuple[list, dict]:
    """月の表の 前の形で済み の行の 止まり・止まりの訳 を空にする（段の関所の 前の形を外す だけが呼ぶ・済んだ日 は書かない）。
    返り: (当てた手順, 前の値)。"""
    入力 = {**_置き場の入力(置き場, _読む(口, 置き場)), "支給年月": 支給年月(支給年月の字), "回": 回(回の字), "今日": 今日の字 or 今日()}
    手順, 前 = 表.前の形を外す(入力)
    return _当てる(口, 置き場, 手順), 前
