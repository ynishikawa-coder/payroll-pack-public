"""tests 全体の pytest の設定（tests の手伝いの読み場所・書く口の証の鍵の置き場）。

作り物の社員・マスタ・勤怠で部品を回す試験は置かない（docs/設計/確かめと止め.md §5）＝残すのは Drive の口の形の照らし（tests/drive口/）と、
作り物無しで決まる規律・道具・版の出し方の試験だけ（tests/README.md）。
"""
import os
import sys
import tempfile
from pathlib import Path

# tests の手伝い（作り物の顧客ID・作り物の写しの印）を import で使う
sys.path.insert(0, str(Path(__file__).resolve().parent))


def pytest_configure(config):
    # 書く口の証の鍵（初期設定/_書く口の証.py）は試験だけの置き場に作る＝手元の本当の鍵を読まない・作らない
    #（命令を子で回す試験が証を組むので、集める前に置き場を決める）
    os.environ["XDG_STATE_HOME"] = tempfile.mkdtemp(prefix="証の鍵-")
