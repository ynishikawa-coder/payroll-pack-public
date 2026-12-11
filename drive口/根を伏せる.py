"""事務所の根の id を、パックの命令の出す字の全部から伏せる 1 か所。

根＝事務所の置き場の根のフォルダ。その id（環境の変数 PAYROLL_OFFICE_ROOT_ID の値か、引数 --根 の値）は鍵と同じに
秘密として扱い、画面・記録へ出さない。drive口 を import した process は、import の時に標準出力と標準エラーを
ここの 伏せて書く で 1 回だけ包む（命令ごとに呼ばない。drive口 を使う命令は全部 drive口 を import する）。
だから命令の訳・止める訳・受けない例外の traceback・警告に根の id が入っても、出る時に「（id を伏せた）」へ替わる。
ほかの id（顧客の物のリンクなど）は変えない（id の形を伏せるのは 下の idの形を伏せる＝止める訳だけ。出口/出す.py は 伏せる の名で渡す）。
会社の名を顧客ID に替える 名を伏せる もここが正本（出口/出す.py は同じ名で渡す）。
伏せる値:
- 環境の変数 PAYROLL_OFFICE_ROOT_ID と PAYROLL_WRITE_LOCK_ROOT_ID（書く窓の札のフォルダ）の今の値（書くたびに読む＝後で置かれても伏せる）。
- 命令の引数 --根 の値（import の時の sys.argv から）と、置き場.根を受け取る が受け取った値（覚える で足す）。
C の段の致命の誤り（Python が sys.stderr を通さずに書く物）は通らない。sys.stdout.buffer へ直に書く物も通らない（パックの命令は書かない）。
"""
from __future__ import annotations

import atexit
import os
import re
import sys

from 芯.字 import そろえる  # 字のならしの正本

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
    from drive口 import 札の根の変数名の既定, 根の変数名の既定
    vs = set(_覚えた)
    for 名 in (根の変数名の既定, 札の根の変数名の既定):
        env = os.environ.get(名, "").strip()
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


_idの形 = re.compile(r"(?<![A-Za-z0-9_-])[A-Za-z0-9_-]{25,}(?![A-Za-z0-9_-])")


def idの形を伏せる(x):
    """止める訳（赤）の字から Drive の id の形（25 字以上の英数・_・-）を <id> に替える。ログ・管理表へ id を出さない。"""
    if isinstance(x, str):
        return _idの形.sub("<id>", x)
    if isinstance(x, list):
        return [idの形を伏せる(v) for v in x]
    if isinstance(x, dict):
        return {k: idの形を伏せる(v) for k, v in x.items()}
    return x


def 名を伏せる(x, 会社: str, 顧客ID: str):
    """人に見せる字・記録の字から会社の名（置き場の 会社）を顧客ID に替える（顧客ID が無ければ <会社>）。並び・辞書は中まで。
    出す の返りと管理表の止まりの理由は会社を顧客ID だけで言う（訳の字が会社の名を持っていても）。"""
    会社 = str(会社 or "").strip()
    if not 会社:
        return x
    替え = str(顧客ID or "").strip() or "<会社>"
    if isinstance(x, str):
        return _名を替える(x, 会社, 替え)
    if isinstance(x, (list, tuple)):
        return [名を伏せる(v, 会社, 替え) for v in x]
    if isinstance(x, dict):
        return {k: 名を伏せる(v, 会社, 替え) for k, v in x.items()}
    return x


_開き括弧 = {"（": "）", "(": ")", "［": "］", "[": "]"}


def _字の類(c: str) -> str:
    """語が続くかを見る字の類（英数・カタカナだけ。漢字・かなは切れ目が字で分からないので続きと見ない＝伏せる側に倒す）。"""
    c = そろえる(c, 大小も=False)
    if c.isascii() and c.isalnum():
        return "英数"
    if "ァ" <= c <= "ヺ" or c == "ー":
        return "カナ"
    return ""


def _名を替える(s: str, 会社: str, 替え: str) -> str:
    """s の中の 会社 を 替え に替える。語の切れ目で照らす（前後が同じ類の字の続き＝別の語の中なら替えない）。
    名のすぐ後に括弧の添え（例 名（支店））が続けば閉じ括弧まで名の欄として一緒に替える。"""
    out, i = [], 0
    while (j := s.find(会社, i)) >= 0:
        k = j + len(会社)
        前 = s[j - 1] if j else ""
        if 前 and _字の類(前) and _字の類(前) == _字の類(会社[0]):
            out.append(s[i:k]); i = k; continue
        閉じ = _開き括弧.get(s[k:k + 1])
        if 閉じ and (e := s.find(閉じ, k + 1)) > 0 and "\n" not in s[k:e]:
            out.append(s[i:j] + 替え); i = e + 1; continue
        後 = s[k:k + 1]
        if 後 and _字の類(後) and _字の類(後) == _字の類(会社[-1]):
            out.append(s[i:k]); i = k; continue
        out.append(s[i:j] + 替え); i = k
    return "".join(out) + s[i:]


for _v in _引数の根(sys.argv[1:]):
    覚える(_v)
atexit.register(_終わりに流す)
