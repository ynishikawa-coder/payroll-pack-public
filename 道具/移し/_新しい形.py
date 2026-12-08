"""移しの部品が共に使う「新しい形」（締めと計算に分けた形・docs/設計/締めと計算.md §8）と「前の形」の名と列。部品ではない（部品の順に入れない）。

新しい形の名と列は型（初期設定/型.json・管理表/型.json・項目.json）から引く（ここに写さない）。
前の形の名（6_計算の結果（人ごと）に同居した 人ごとの月の数字 と 締めの記録・管理表の 8_既定）は型から消えたので、
読むのは 道具/移し/ だけで、その字はここ 1 か所に置く。
"""
from __future__ import annotations

import importlib.util
import re
import sys
from pathlib import Path

根 = Path(__file__).resolve().parents[2]
if str(根) not in sys.path:
    sys.path.insert(0, str(根))

from 初期設定 import 型の口  # noqa: E402
from 月次 import 台帳の形  # noqa: E402


def _段の解決():
    名 = "初期設定_段の解決_移し"
    if 名 not in sys.modules:
        s = importlib.util.spec_from_file_location(名, 根 / "初期設定" / "段の解決.py")
        m = importlib.util.module_from_spec(s)
        sys.modules[名] = m
        s.loader.exec_module(m)
    return sys.modules[名]


# ── 新しい形（型から引く）
# 台帳: 締まった勤怠（人の列・月の語・締めの列）
締まった勤怠のタブ = 台帳の形.Driveのタブの名("締まった勤怠")
締めの列 = tuple(台帳の形.締めの列)
締まった勤怠の列 = tuple(台帳の形.見出し("締まった勤怠"))
締まった勤怠の鍵 = ("会社", "支給月", "NO")
_人の列 = tuple(台帳の形.人の列)
月の語 = tuple(c for c in 締まった勤怠の列 if c not in _人の列 and c not in 締めの列)

# マスタ: ルールのタブ（列の名は内の名。Drive では 会社→顧客ID へ読み替える＝型の口.Driveの列の読み替え）
_マ = 型の口.名("マスタ")
締めのルールのタブ = 型の口.タブの名(_マ, 型の口.ルールのタブ["締め"])
計算のルールのタブ = 型の口.タブの名(_マ, 型の口.ルールのタブ["計算"])
ルールの列 = tuple(型の口.見出し(_マ, 型の口.ルールのタブ["締め"]))
写した出所 = _段の解決().出所の写し
写さない = frozenset({"端数.時間単価", "端数.割増の総額", "端数.時間外の時間"})   # 事務所の既定を会社へ写さず、会社に問う

# 質問と回答 1_問い の 仕事 の列（型の列）
問いの仕事の列 = "仕事"

# 管理表: 事務所の既定のタブ（Driveの版 と 写し の行もここ）
_管 = 型の口.名("管理表")
既定のタブ = 型の口.タブの名(_管, "既定")


# ── 前の形（型から消えた名。読むのは 道具/移し/ だけ）
前の形の人ごとのタブ = "6_計算の結果（人ごと）"   # 人ごとの月の数字 と 締めの記録 が同居した台帳のタブ
前の形の状態 = "状態"   # 人ごとの月の数字 の列（新しい形に列が無い）
前の形の締めだけの列 = ("締めの状態", "締めた日", "残る問いの番号", "締めた時のパックの版")   # 締めの記録 だけの列
前の形の人ごとの列 = (*_人の列, 前の形の状態, *月の語)   # 人ごとの月の数字 の列
前の形の見出し = (*前の形の人ごとの列, *前の形の締めだけの列)   # 同居のタブの見出し（持ち主の列の後ろに締めの記録だけの列）
状態の読み替え = {"締まった": "締めた"}   # 前の形の 締めの状態 の字 → 新しい形の字（ほかの字はそのまま）
前の形の既定のタブ = "8_既定"   # 管理表の事務所の既定（新しい形は 既定のタブ）


def 仕事(名: str) -> str | None:
    """項目の名 → "締め" か "計算"（項目.json の 仕事）。知らない項目は None（推さない＝問う）。"""
    try:
        v = 型の口.仕事(名)
    except KeyError:
        return None
    return v if v in ("締め", "計算") else None


def ルールのタブ(仕事の名: str) -> str:
    return 締めのルールのタブ if 仕事の名 == "締め" else 計算のルールのタブ


# ── 畳んだ項目（版の記録が正本。名の一覧をここに写さない）
_畳んだ字 = re.compile(r"項目 `([^`]+)` を畳")


def 畳んだ項目() -> frozenset[str]:
    """版の記録（CHANGELOG.md と CHANGELOG.d の断片）に「項目 `<名>` を畳」と書かれた項目の名（書き方は CHANGELOG.d/README.md）。
    今の項目.json に在る名は畳んでいない（同じ名を足し直した）ので外す。"""
    字 = [(根 / "CHANGELOG.md").read_text(encoding="utf-8"),
          *(f.read_text(encoding="utf-8") for f in sorted((根 / "CHANGELOG.d").glob("*.txt")))]
    今 = {x["項目"] for x in 型の口.項目たち()}
    return frozenset(n for t in 字 for n in _畳んだ字.findall(t) if n not in 今)
