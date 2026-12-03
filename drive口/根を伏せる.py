"""事務所の根の id を、パックの命令の出す字の全部から伏せる 1 か所。

根＝事務所の置き場の根のフォルダ。その id（環境の変数 PAYROLL_OFFICE_ROOT_ID の値か、引数 --根 の値）は鍵と同じに
秘密として扱い、画面・記録へ出さない。drive口 を import した process は、import の時に標準出力と標準エラーを
ここの 伏せて書く で 1 回だけ包む（命令ごとに呼ばない。drive口 を使う命令は全部 drive口 を import する）。
だから命令の訳・止める訳・受けない例外の traceback・警告に根の id が入っても、出る時に「（id を伏せた）」へ替わる。
ほかの id（顧客の物のリンクなど）は変えない（id の形を伏せるのは 出口/出す.py の 伏せる＝止める訳だけ）。
伏せる値:
- 環境の変数 PAYROLL_OFFICE_ROOT_ID の今の値（書くたびに読む＝後で置かれても伏せる）。
- 命令の引数 --根 の値（import の時の sys.argv から）と、置き場.根を受け取る が受け取った値（覚える で足す）。
C の段の致命の誤り（Python が sys.stderr を通さずに書く物）は通らない。sys.stdout.buffer へ直に書く物も通らない（パックの命令は書かない）。
"""
from __future__ import annotations

import atexit
import os
import sys

伏せた印 = "（id を伏せた）"
_覚えた: set[str] = set()


def 覚える(値: str | None) -> None:
    """伏せる値を 1 つ足す（空は足さない）。"""
    v = (値 or "").strip()
    if v:
        _覚えた.add(v)


def _引数の根(argv: list[str]) -> list[str]:
    out = []
    for i, a in enumerate(argv):
        if a == "--根" and i + 1 < len(argv):
            out.append(argv[i + 1])
        elif a.startswith("--根="):
            out.append(a.split("=", 1)[1])
    return out


def 伏せる値たち() -> list[str]:
    from drive口 import 根の変数名の既定
    vs = set(_覚えた)
    env = os.environ.get(根の変数名の既定, "").strip()
    if env:
        vs.add(env)
    return sorted(vs, key=len, reverse=True)   # 長い方から替える（片方がもう片方を含む時に欠けを残さない）


def 伏せる(s) -> str:
    """字の中の根の id を 伏せた印 に替える → 字。"""
    s = str(s)
    for v in 伏せる値たち():
        s = s.replace(v, 伏せた印)
    return s


def _持ち越す長さ(s: str, 値たち: list[str]) -> int:
    """s の尾が伏せる値の頭（全部でない）と同じなら、その長さ（次の write と合わせて伏せるため持ち越す）。"""
    n = 0
    for v in 値たち:
        for k in range(min(len(v) - 1, len(s)), n, -1):
            if s.endswith(v[:k]):
                n = k
                break
    return n


class 伏せて書く:
    """字を書く先（sys.stdout・sys.stderr）を包み、書く物の中の根の id を伏せてから書く。
    1 回の write の尾が根の id の書きかけに見える時だけ、その尾を次の write か flush まで持つ（id を途中で切って出さない）。"""

    def __init__(self, 元):
        self._元, self._残り = 元, ""

    def write(self, s):
        字 = self._残り + s
        値たち = 伏せる値たち()
        if not 値たち:
            self._残り = ""
            self._元.write(字)
            return len(s)
        字 = 伏せる(字)
        n = _持ち越す長さ(字, 値たち)
        self._残り = 字[len(字) - n:] if n else ""
        self._元.write(字[:len(字) - n] if n else 字)
        return len(s)

    def writelines(self, lines):
        for x in lines:
            self.write(x)

    def flush(self):
        if self._残り:
            self._元.write(self._残り)
            self._残り = ""
        self._元.flush()

    def __getattr__(self, 名):
        return getattr(self._元, 名)


def 包む() -> None:
    """この process の標準出力と標準エラーを 伏せて書く で包む（何度呼んでも 1 回だけ）。"""
    for 名 in ("stdout", "stderr"):
        元 = getattr(sys, 名)
        if 元 is not None and not isinstance(元, 伏せて書く):
            setattr(sys, 名, 伏せて書く(元))


def _終わりに流す():
    for 名 in ("stdout", "stderr"):
        f = getattr(sys, 名, None)
        if isinstance(f, 伏せて書く):
            try:
                f.flush()
            except Exception:
                pass


for _v in _引数の根(sys.argv[1:]):
    覚える(_v)
atexit.register(_終わりに流す)
