"""tests 全体の pytest の設定。

パックは既定を持たない＝芯/設定の表.json は答えを持たず、空の決まりは 芯/設定.py の 足りない名 が名を返し、読む所が止める（埋めない）。
作り物の事務所が「既定」のタブに書いた答えは tests/作り物の事務所の答え.json の 1 か所に置き、`作り物の事務所の答え` で渡す
（多くの試験は「決まりは答え済み」の前提で 1 つの決まりの振る舞いを見る＝試験ごとに名を書かない）。試験の作る道具が決まりへ重ねて使う。

同じ形で、作り物の会社は 3 つの丸め（初期設定/段の解決.py の `根拠の要る丸め`）を会社に確かめ済み（変更の記録に確認済の会社の行が在る）、
として回す（`丸めを確かめた会社`）。確かめた記録の無い会社が仮になる事を見る試験は `@pytest.mark.丸めの根拠を見る` を付けて外す。
"""
import json
import os
import tempfile
from pathlib import Path

import sys

import pytest

# 試験の中の「AI の読み」（tests/AIの読み.py）をどの試験からも import AIの読み で使う
sys.path.insert(0, str(Path(__file__).resolve().parent))


def pytest_configure(config):
    # 書く口の証の鍵（初期設定/_書く口の証.py）は試験だけの置き場に作る＝手元の本当の鍵を読まない・作らない
    #（試験の file が読み込みの時に証を組むので、集める前に置き場を決める）
    os.environ["XDG_STATE_HOME"] = tempfile.mkdtemp(prefix="証の鍵-")
    config.addinivalue_line("markers", "既定の答え無し: 作り物の事務所の「既定」の答えを外す（空の決まりを仮＋問いにする事を見る）")
    config.addinivalue_line("markers", "丸めの根拠を見る: 作り物の会社が丸めを確かめ済みとする前提を外す（記録の無い会社を仮にする事を見る）")


_答えの置き場 = Path(__file__).resolve().parent / "作り物の事務所の答え.json"


def 作り物の事務所の答え() -> dict:
    """作り物の事務所の「既定」のタブの答え（名 → 値。呼ぶたびに新しい写し）。"""
    return json.loads(_答えの置き場.read_text(encoding="utf-8"))["答え"]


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
def 丸めを確かめた会社(request, monkeypatch):
    if request.node.get_closest_marker("丸めの根拠を見る"):
        return
    from 初期設定 import 段の解決   # 段の解決のどの写しも 正の module の 丸めの仮 を通る（1 か所で外す）
    monkeypatch.setattr(段の解決, "丸めの仮", lambda *a, **k: {})


def 固定月給の判定の表(決まり=None, 人=None) -> dict:
    """試験だけの口: 段の解決.解く が出す `固定月給の判定` と同じ物（{**決まり, **人} を 1 人 1 回判定）を、
    段の解決を通さず 集計する・計算する を直に呼ぶ試験へ渡す。本筋の呼び元は 段の解決.解く の 1 か所だけ。"""
    from 芯.形 import 固定月給で勤怠を使わないか
    決まり, 人 = 決まり or {}, 人 or {}
    return {k: 固定月給で勤怠を使わないか({**(決まり.get(k) or {}), **(人.get(k) or {})}) for k in {*決まり, *人}}


def 一人の固定月給の判定(v) -> bool | None:
    """試験だけの口: 値たち 1 人分の 固定月給の判定（段の解決.解く が出す答えと同じ）。"""
    return 固定月給の判定の表({0: v or {}})[0]
