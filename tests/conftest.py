"""tests 全体の pytest の設定。

作り物の事務所は「既定」のタブに、芯/設定の表.json の見当のとおりの答えを書いてある、として回す（`見当を答えた事務所`）。
パックは既定を持たない＝空の決まりは見当で仮に計算し、その人を仮＋問いにして出口へ出さない（芯/設定.py の 空を見当で埋める）。
多くの試験は「決まりは答え済み」の前提で 1 つの決まりの振る舞いを見る＝ここでその答えを 1 か所で渡す（試験ごとに 58 の名を書かない）。
答えの無い決まりが仮になる事を見る試験は `@pytest.mark.既定の答え無し` を付けて、この答えを外す（tests/計算/test_計算_黙って埋めない.py）。

同じ形で、作り物の会社は 3 つの丸め（初期設定/丸めの根拠.py の `根拠の要る丸め`）を会社に確かめ済み（変更の記録に確認済の会社の行が在る）、
として回す（`丸めを確かめた会社`）。確かめた記録の無い会社が仮になる事を見る試験は `@pytest.mark.丸めの根拠を見る` を付けて外す
（tests/作り物/test_作り物_丸めの根拠.py）。
"""
import os
import tempfile

import pytest

from 芯 import 設定


def pytest_configure(config):
    # 書く口の証の鍵（初期設定/_書く口の証.py）は試験だけの置き場に作る＝手元の本当の鍵を読まない・作らない
    #（試験の file が読み込みの時に証を組むので、集める前に置き場を決める）
    os.environ["XDG_STATE_HOME"] = tempfile.mkdtemp(prefix="証の鍵-")
    config.addinivalue_line("markers", "既定の答え無し: 作り物の事務所の「既定」の答えを外す（空の決まりを仮＋問いにする事を見る）")
    config.addinivalue_line("markers", "丸めの根拠を見る: 作り物の会社が丸めを確かめ済みとする前提を外す（記録の無い会社を仮にする事を見る）")


会社の決まりで要る人だけ = ("委託.社保と源泉の元に入れる",)


@pytest.fixture(autouse=True)
def 見当を答えた事務所(request, monkeypatch):
    if request.node.get_closest_marker("既定の答え無し"):
        return
    元 = 設定.空を見当で埋める

    def 答え済み(値たち, 読む所):
        値, _ = 元(値たち, 読む所)
        # 要る人だけ 芯/計算/要る値.py が問う会社の決まりも、事務所の「既定」に見当のとおりが書いてある
        #（支払.賃金の形 は人ごとの値＝答えを渡さない）
        for 名 in 会社の決まりで要る人だけ:
            if 読む所 in 設定.表()[名]["読む所"] and 値.get(名) in (None, ""):
                値[名] = 設定.表()[名]["見当"]
        return 値, []   # 事務所の「既定」に見当のとおりが書いてある＝空ではない（仮にしない）

    monkeypatch.setattr(設定, "空を見当で埋める", 答え済み)


# ---- 確認ページの道具が手元に無い時（CONTRIBUTING §4）----
# 確認ページを作る口は型を土台の qa-html の check.mjs から読む（repo に写さない）。道具の入っていない手元では、作る口が
# `確認ページ.道具が無い`（FileNotFoundError の子）で止まる＝試験の誤りではない。その時だけ skip にする（確認ページ・設問・出す・答え合わせの試験）。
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
    from 初期設定 import 丸めの根拠   # 段の解決のどの写しも この module の 仮 を通る（1 か所で外す）
    monkeypatch.setattr(丸めの根拠, "仮", lambda *a, **k: {})
