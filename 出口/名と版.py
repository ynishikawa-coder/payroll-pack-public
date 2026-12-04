"""出力の名と版。名は出口が付ける（人が付けない・雛形から写さない）。名の形・物・置き場の正本は 初期設定/型.json の
「名の形」.出す物 と「木」（ここは 型の口 から読む＝写さない）。

  <月の置き場>/<出す物>/<物>_<会社>_<支給月>_v<n>
会社は会社の呼び名（Drive の型 §1: 全部のシートの列「会社」と同じ字。型に会社の番号は無い）＝月次 が渡す 会社名 のまま。
2_出す物/ には最新の版 1 つだけ（物で分けたフォルダは切らない）。出し直したら前の版を会社の根の `9_履歴/` へ移す。
ここは名を組むだけ: 2_出す物/ に今ある名と 9_履歴/ にある名は 出口/出す.py が Drive から読んで渡し、
ここは新しい名と 9_履歴/ へ移す名を返す。

出口の支給月の字は `出す支給月` 1 か所: 名は `出す支給月` で直した字（月 `YYYY-MM`・賞与 `YYYY-MM-賞与`）を書き、
`名の頭`・`出す名か` で名の形を照らす（形を写さない）。
字を組むのは入口・芯と同じ正本（芯/支給月の字.py の `字にする`）＝出口は形を照らすだけで字を組まない。
"""
from __future__ import annotations

import re
import sys
from dataclasses import dataclass
from pathlib import Path

from .行 import 支給月を確かめる

_根 = Path(__file__).resolve().parent.parent


def _名の字():
    """名を照らす前に揃える 1 か所（月次/台帳の形.py の 名の字＝NFC）。月次/__init__.py・届いた物.py と同じ名で読む
    （同じ物を 2 つ持たない・写さない）。Drive から NFD（濁点が分かれた形）で渡る名も、付けた名と同じ字の並びで照らす。"""
    名 = "月次_台帳の形"
    if 名 not in sys.modules:
        import importlib.util
        spec = importlib.util.spec_from_file_location(名, _根 / "月次" / "台帳の形.py")
        m = importlib.util.module_from_spec(spec)
        sys.modules[名] = m
        spec.loader.exec_module(m)
    return sys.modules[名].名の字


def _型の口():
    """Drive の木と名の形の正本（初期設定/型.json の「木」「名の形」）を読む口。"""
    from 初期設定 import 型の口
    return 型の口


出す置き場 = _型の口().名("出す物")   # 月の置き場（2_月ごと/<月>/）の中
履歴の置き場 = _型の口().名("履歴")   # 会社の根（10_会社/<組>/）の中
# 出口が知る物（型.json の 名の形.出す物.物）→ 置く所（どれも 2_出す物/ の直下）。物の名は出す名の頭 `<物>_` にもなる
出す物の置き場 = {物: 出す置き場 for 物 in _型の口().出す物たち()}
# 出す物の照らしを通らず担当者へ渡す物（同じ 2_出す物/ に同じ名と版で置く・出す命令（出口/出す.py）が書く物には入れない＝出荷の物と混ぜない）。
# 確定した勤怠＝確定した勤怠のシート（人ごとの月の合計と直した所・月次/勤怠のシート.py が作る・Drive の型 §2・§4）
渡す物の置き場 = {"確定した勤怠": 出す置き場}


回たち = ("月", "賞与")


def パックの版() -> str:
    """CHANGELOG の一番上の版の節（`## [vX.Y.Z]`）。未リリースの記録の断片（`CHANGELOG.d/` の README の外の file）か
    「未リリース」の行があれば `+未リリース` を付ける（版の印の中身でない。版を出す PR が断片を版の節にして消す＝
    CHANGELOG.d/README.md）。読めなければ空。"""
    try:
        t = (_根 / "CHANGELOG.md").read_text(encoding="utf-8")
    except OSError:
        return ""
    m = re.search(r"^## \[(v\d+\.\d+\.\d+)\]", t, re.M)
    if not m:
        return ""
    頭 = t[: m.start()]
    未 = re.search(r"^## 未リリース\s*$(.*)", 頭, re.M | re.S)
    断片 = _根 / "CHANGELOG.d"
    断片がある = 断片.is_dir() and any(f.name != "README.md" for f in 断片.iterdir())
    行がある = bool(未 and re.search(r"^\s*-\s+\S", 未.group(1), re.M))
    return m.group(1) + ("+未リリース" if 断片がある or 行がある else "")


def _支給月の字():
    """支給月の字の正本（芯/支給月の字.py）。使う時に読む＝出す物の置き場などは芯の無い写しからも読める（形.py の 出す語 と同じ）。"""
    from 芯 import 支給月の字
    return 支給月の字


def 月次の支給月か(支給月) -> bool:
    """月を回す・賞与を回す に渡す支給月の字 `YYYY.MM支給` か（出口の字は受けない。形の名は 芯/支給月の字 のまま）。"""
    return _支給月の字().その形か(支給月, "殻")


def 出す支給月(支給月: str, 回: str = "月") -> str:
    """名が書く支給月の字（正本）: 月 `YYYY-MM`・賞与 `YYYY-MM-賞与`。
    受ける字は 月次・段の解決の `YYYY.MM支給` か、この形そのもの。ほかの形・回と合わない `-賞与`・知らない回は止める。"""
    if 回 not in 回たち:
        raise ValueError(f"回 {回!r} は {'・'.join(回たち)} のどれでもない")
    if not isinstance(支給月, str):
        raise ValueError(f"支給月の形が違う: {支給月!r}（YYYY.MM支給 か YYYY-MM か YYYY-MM-賞与）")
    if 月次の支給月か(支給月):
        年月 = _支給月の字().読む(支給月)
    else:
        try:
            支給月を確かめる(支給月)
        except ValueError:
            raise ValueError(f"支給月の形が違う: {支給月!r}（YYYY.MM支給 か YYYY-MM か YYYY-MM-賞与）") from None
        if 支給月.endswith("-賞与") and 回 != "賞与":
            raise ValueError(f"支給月 {支給月} は賞与の字で、回 {回} と合わない")
        年月 = _支給月の字().読む(支給月.removesuffix("-賞与"))
    return _支給月の字().字にする(*年月, "中", 賞与=回 == "賞与")


def 名の頭(物: str, 会社: str, 支給月: str) -> str:
    """出す名の版の番号の前まで `<物>_<会社>_<支給月>_v`。支給月は `出す支給月` の字だけ受ける。"""
    支給月を確かめる(支給月)
    return f"{物}_{会社}_{支給月}_v"


def 出す名か(名, 物: str, 会社: str, 支給月: str) -> bool:
    """名が `名を付ける` の付けた形 `<物>_<会社>_<支給月>_v<n>`（拡張子なし）か。支給月が出口の字でなければ False。"""
    try:
        頭 = 名の頭(物, 会社, 支給月)
    except ValueError:
        return False
    字 = _名の字()   # Drive から NFD で渡る名も同じ名と照らす
    return isinstance(名, str) and re.fullmatch(re.escape(字(頭)) + r"\d+", 字(名)) is not None


def 置き場の名の外(名たち, 会社: str, 支給月: str) -> list[str]:
    """2_出す物/ の直下の名のうち、その会社・支給月の置き場の名の形（出す物・渡す物の `<物>_<会社>_<支給月>_v<n>`・
    回は 月・賞与・拡張子つきも）のどれでもない名（並びの順のまま）。名の形の外の物（前の仕組みの確認ページの写し・
    前の月の字の名・「(1)」の写しなど）が置き場に残ると、前の版の番号と出した物が人に見分けられない＝出す前に止める。
    支給月が読めなければ全部を外として返す（黙って通さない）。"""
    頭たち = []
    for 回 in 回たち:
        try:
            字 = 出す支給月(支給月, 回)
        except ValueError:
            continue
        頭たち += [名の頭(物, 会社, 字) for 物 in (*出す物の置き場, *渡す物の置き場)]
    字 = _名の字()   # 照らすのは NFC の字・返すのは渡された字のまま
    頭たち = [字(頭) for 頭 in 頭たち]
    return [n for n in 名たち
            if not (isinstance(n, str) and any(re.fullmatch(re.escape(頭) + r"\d+(\.[^./]*)?", 字(n)) for 頭 in 頭たち))]


@dataclass(frozen=True)
class 出す名:
    フォルダ: str          # 月の置き場の中の置き場（2_出す物）
    名: str                # 拡張子なし
    版: int
    履歴へ移す: tuple[str, ...]   # 2_出す物/ から会社の根の 9_履歴/ へ移す名（渡された字のまま）


def 渡す名を付ける(物: str, 会社: str, 支給月: str, 今ある名, 履歴にある名) -> 出す名:
    """出す物の外で担当者へ渡す物（`渡す物の置き場`）の名と版。付け方と照らしは 名を付ける と同じ 1 か所。"""
    return _名を付ける(物, 会社, 支給月, 今ある名, 履歴にある名, 渡す物の置き場)


def 名を付ける(物: str, 会社: str, 支給月: str, 今ある名, 履歴にある名) -> 出す名:
    """出口/出す.py が出す物の名と版（下の _名を付ける・置き場は 出す物の置き場）。"""
    return _名を付ける(物, 会社, 支給月, 今ある名, 履歴にある名, 出す物の置き場)


def _名を付ける(物: str, 会社: str, 支給月: str, 今ある名, 履歴にある名, 置き場の表: dict) -> 出す名:
    """今ある名＝その月の置き場の 2_出す物/ の直下の名・履歴にある名＝会社の根の 9_履歴/ の名（版の番号を戻さないために見る）。

    新しい版はその物・会社・支給月の前の版（どちらの置き場の名も・拡張子つきも）の最大の次。前の版は 出口/出す.py が Drive の
    2_出す物/・9_履歴/ から読んで 2 つとも渡す（前の版が無ければ空の並び `[]`）。渡さない（None）時は止める＝前の版を見ずに黙って v1 を付けない
    （2026-11: 前の仕組みで v6 まで出した置き場に v1 を出しかけた）。名の並びでなく 1 つの字を渡した時も止める。"""
    for 何, 並び in (("今ある名（2_出す物/ の名）", 今ある名), ("履歴にある名（9_履歴/ の名）", 履歴にある名)):
        if not isinstance(並び, (list, tuple)):   # None・字・dict・使い切る並び（generator）も止める
            raise ValueError(f"{物}: {何} を名の並びで渡す（前の版が無ければ []）。渡さないと前の版の番号を見られない＝版を付けない"
                             f"（受けた物: {並び!r}）")
        if any(not isinstance(n, str) for n in 並び):
            raise ValueError(f"{物}: {何} の中身は名の字だけで渡す（Drive の一覧の dict などは名の字へ直す）。字でない物は版を読めない"
                             f"＝黙って v1 を付けない（受けた物: {並び!r}）")
    if 物 not in 置き場の表:
        raise ValueError(f"物「{物}」は {'・'.join(置き場の表)} の外")
    if not str(会社).strip() or str(会社) != str(会社).strip() or re.search(r'[/\\\x00-\x1f]', str(会社)):
        raise ValueError(f"会社は会社の呼び名（型の列「会社」と同じ字・前後の空白と / \\ と制御の字の無い字）で渡す: {会社!r}")
    頭 = 名の頭(物, 会社, 支給月)
    字 = _名の字()   # Drive の名は NFD で渡る事がある＝NFC に揃えて照らす（照らさずに v1 を付け直さない）。移す名は渡された字のまま
    pat = re.compile(re.escape(字(頭)) + r"(\d+)(\.[^./]*)?$")
    前 = []
    for n in 今ある名:
        m = pat.match(字(n))
        if m:
            前.append((int(m.group(1)), str(n)))
    古い = [int(m.group(1)) for m in map(pat.match, map(字, 履歴にある名)) if m]
    版 = max([v for v, _ in 前] + 古い, default=0) + 1
    return 出す名(フォルダ=置き場の表[物], 名=f"{頭}{版}", 版=版,
                 履歴へ移す=tuple(n for _, n in sorted(前)))
