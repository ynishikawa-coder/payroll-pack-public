"""管理表の事務所の既定のタブの「新しい形」と「前の形」の名。道具/移し/既定のタブ.py だけが読む。部品ではない（部品の順に入れない）。

新しい形の名は型（管理表/型.json）から引く（ここに写さない）。前の形の名（管理表の 8_既定）は型から消えたので、
読むのは 道具/移し/ だけで、その字はここ 1 か所に置く。
"""
from __future__ import annotations

import sys
from pathlib import Path

根 = Path(__file__).resolve().parents[2]
if str(根) not in sys.path:
    sys.path.insert(0, str(根))

from 初期設定 import 型の口  # noqa: E402

既定のタブ = 型の口.タブの名(型の口.名("管理表"), "既定")   # 管理表の事務所の既定のタブ（Driveの版 と 写し の行もここ）
前の形の既定のタブ = "8_既定"   # 管理表の事務所の既定の前の形のタブ（新しい形は 既定のタブ）
