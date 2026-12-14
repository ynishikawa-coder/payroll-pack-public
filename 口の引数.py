"""命令の引数の読み方（パックの命令の全部が通る 1 か所）。

使い方の誤り（知らない旗・要る引数が無い・選べない値）は終わりの値 64（使い方の誤り＝EX_USAGE）で返す。
argparse の既定は 2 で、パックの命令の多くは 2 を「止めた（人の答え待ち）」に使う。同じ 2 だと、窓は終わりの値だけで
「人に聞く」と「打ち間違いを直す」を見分けられない（台帳 2026-12-03）。命令は argparse.ArgumentParser を直に作らず、
ここの 引数の読み を作る。argparse を使わず自分で口の名を読む命令は、口の名が無い・知らない時に 知らない口 を投げるか
使い方を誤った で抜ける。

パックの誤り（読む名が無い・import できない・module に無い属性を読む＝入力を直しても通らない）は終わりの値 70（EX_SOFTWARE）。
入力の崩れ（2）と同じ値にすると、窓は入力を疑って直しに行き、パックの壊れが「拒む」に紛れて見えない（v0.87.102 の
答えの表.py の import 漏れは「入力の形が崩れた＝読めない（NameError …）」の 2 で返り、問いの鍵つきの答えが全部拒まれた）。
"""
import argparse
import sys
import traceback
import types
from pathlib import Path

使い方の誤り = 64
パックの誤り = 70
_根 = Path(__file__).resolve().parent


class 引数の読み(argparse.ArgumentParser):
    """argparse.ArgumentParser と同じ。使い方の誤りだけ終わりの値 64 で返す（下の口〔add_subparsers〕も同じ型で作られる）。"""

    def error(self, message):
        self.print_usage(sys.stderr)
        self.exit(使い方の誤り, f"{self.prog}: error: {message}\n")


class 知らない口(ValueError):
    """口の名が無い・知らない＝使い方の誤り（終わりの値 64）。入力の形の崩れ・判断の赤（2）と混ぜない。"""


def 使い方を誤った(訳: str):
    """使い方の誤りを stderr に書いて終わりの値 64 で抜ける（自分で引数を読む命令の出口）。"""
    print(訳, file=sys.stderr)
    sys.exit(使い方の誤り)


def 口の名(argv, 名たち, 使い方: str) -> str:
    """argv（命令の名を除いた引数）から口の名を 1 つ取る。無い・知らない時は 64 で抜ける。
    stdin を読む前に呼ぶ＝打ち間違いの名に空・崩れた stdin が来ても、入力の崩れ（2）でなく使い方の誤り（64）になる。"""
    if len(argv) != 1:
        使い方を誤った(使い方)
    if argv[0] not in 名たち:
        使い方を誤った(f"知らない口: {argv[0]!r}（{'・'.join(名たち)} のどれか）")
    return argv[0]


def パックの誤りか(e: BaseException) -> bool:
    """入力に依らずパックの中（か入れた道具）が壊れた例外か。読む名が無い（NameError・UnboundLocalError）・import できない・
    構文が崩れた・module に無い属性を読んだ。型の崩れ（TypeError・KeyError・ほかの物の AttributeError）は入力の崩れでも起きる＝入れない。"""
    if isinstance(e, (NameError, ImportError, SyntaxError)):
        return True
    return isinstance(e, AttributeError) and isinstance(getattr(e, "obj", None), types.ModuleType)


def _根からの所(filename, lineno) -> str:
    try:
        return f"{Path(filename).resolve().relative_to(_根).as_posix()}:{lineno}"
    except (ValueError, TypeError, OSError):
        return ""


def 起きた所(e: BaseException) -> str:
    """例外が起きたパックの中の一番深い所（`path:行`・path は repo の根から）。パックの外だけなら空。"""
    所 = ""
    for f in traceback.extract_tb(e.__traceback__):
        所 = _根からの所(f.filename, f.lineno) or 所
    if isinstance(e, SyntaxError) and e.filename:
        所 = _根からの所(e.filename, e.lineno) or 所
    return 所
