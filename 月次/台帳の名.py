"""年の台帳のタブの名と、日のタブの写しの列の正本（月次の中の 1 か所・置き場を開かない）。

タブの名の正本は 型.json（初期設定/型の口.py が読む）。月次は物の名（鍵）で呼び、型の名へここで結ぶ:
- 型に同じ名のタブが在ればそれ（例 `締まった勤怠`）。
- 在るタブの名の並びを渡された時は、型.json でその役のタブの「名」（例 `4_直した勤怠（日）`）が在ればそれ。
- 番号つきの名なら番号を外した名で結ぶ。
- それ以外の名へは結ばない（古いタブの名を新しいタブへ読み替えない）。
"""
import re
import sys
from pathlib import Path

_根 = Path(__file__).resolve().parent.parent
_番号 = re.compile(r"\d+_")

# 日のタブの写しの列（人が見るための写し・芯は読まない）と、1 次と 2 次で比べない列（写し＋殻が書く原本の Drive の URL）。
写しの列 = ("氏名", "曜日", "出勤の時刻", "退勤の時刻", "休憩の合計", "労働の合計")
比べない列 = (*写しの列, "原本のリンク")
# この行を計算に使わない訳を LLM が書く列（流し込みと検品.md §4.1・§5.2）。事実でない＝1 次と 2 次の値の比べにも入れない
外した列 = "外した"


def 型の口():
    """型の口（初期設定/型の口.py）をそのまま返す（写しの module を作らない＝読み込みは 1 つ）。"""
    if str(_根) not in sys.path:
        sys.path.insert(0, str(_根))
    from 初期設定 import 型の口 as 口
    return 口


def 番号を外す(名: str) -> str:
    return _番号.sub("", str(名), count=1) if _番号.match(str(名)) else str(名)


def タブの名(シート: str, 鍵: str, 名たち=None) -> str:
    """物の名（鍵）→ 型のそのシートのタブの名。結べなければ鍵のまま返す（型の口が無いタブとして止める）。"""
    if 名たち is None:
        名たち = _名たち(シート)
    名たち = list(名たち)
    if 鍵 in 名たち:
        return 鍵
    for n in _型の名(シート, 鍵):
        if n in 名たち:
            return n
    for n in 名たち:
        if 番号を外す(n) == 鍵:
            return n
    return 鍵


def _型の名(シート: str, 鍵: str) -> list[str]:
    """役の名（鍵）→ 型.json のそのタブの Drive の名（シートが空なら全てのシートから・在るタブの名の並びと照らして 1 つに決まる）。"""
    return [t["名"] for sh in 型の口().型()["シート"] if not シート or シート in (sh.get("シート"), sh.get("役"))
            for t in sh["タブ"] if t.get("タブ") == 鍵 and t.get("名")]


def _名たち(シート: str) -> list[str]:
    for sh in 型の口().型()["シート"]:
        if sh.get("シート") == シート:
            return [t["タブ"] for t in sh["タブ"]]
    return []
