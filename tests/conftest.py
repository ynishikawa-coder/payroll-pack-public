"""tests 全体の pytest の設定（書く口の証の鍵の置き場・確認ページの道具が無い時の skip）。

作り物の社員・マスタ・勤怠で部品を回す試験は置かない（docs/設計/確かめと仮.md §5）＝作り物の事務所の答え・固定月給の判定の口は畳んだ。
"""
import os
import tempfile
from pathlib import Path

import sys

import pytest

# tests の手伝い（作り物の顧客ID・作り物の写しの印・確認ページの検査の道具）を import で使う
sys.path.insert(0, str(Path(__file__).resolve().parent))


def pytest_configure(config):
    # 書く口の証の鍵（初期設定/_書く口の証.py）は試験だけの置き場に作る＝手元の本当の鍵を読まない・作らない
    #（試験の file が読み込みの時に証を組むので、集める前に置き場を決める）
    os.environ["XDG_STATE_HOME"] = tempfile.mkdtemp(prefix="証の鍵-")


# ---- 確認ページの道具が手元に無い時（CONTRIBUTING §4）----
# 確認ページを作る口は型を土台の qa-html の check.mjs から読む（repo に写さない）。道具の入っていない手元では、作る口が
# `確認ページ.道具が無い`（FileNotFoundError の子）で止まる＝試験の誤りではない。その時だけ skip にする（確認ページ・設問・出す の試験）。
# - CI（環境に CI=true）では skip にしない: 道具が無ければ赤のまま（ci.yml が取って渡す・tests/確認ページ/test_確認ページの検査の道具.py）。
# - 道具が入っているのに壊れている（QA_HTML_CHECK の file が無い・docs-kit が 2 つに割れる・古い check.mjs）は skip にしない＝赤。

_無い訳 = "土台の qa-html の check.mjs（窓は入った plugin docs-kit）か node が手元に無い（CI では赤）"


def 道具が無いで止まった(例外: BaseException | None) -> bool:
    # 確認ページ.py は試験ごとに別の名で読み込まれる（importlib）＝型を名で見る（同じ file の同じ型）
    return 例外 is not None and isinstance(例外, FileNotFoundError) and any(c.__name__ == "道具が無い" for c in type(例外).__mro__)


@pytest.hookimpl(hookwrapper=True)
def pytest_runtest_makereport(item, call):
    outcome = yield
    rep = outcome.get_result()
    if os.environ.get("CI") == "true" or call.excinfo is None or rep.when not in ("setup", "call"):
        return
    if 道具が無いで止まった(call.excinfo.value):
        rep.outcome = "skipped"
        rep.longrepr = (str(item.path), item.location[1] or 0, f"Skipped: {_無い訳}: {call.excinfo.value}")


@pytest.fixture(autouse=True)
def 丸めを確かめた会社(monkeypatch):
    """残した試験の会社は 3 つの丸め（初期設定/段の解決.py の `根拠の要る丸め`）を確かめ済みとして回す。"""
    from 初期設定 import 段の解決   # 段の解決のどの写しも 正の module の 確かめ待ちの丸め を通る（1 か所で外す）
    monkeypatch.setattr(段の解決, "確かめ待ちの丸め", lambda *a, **k: {})
