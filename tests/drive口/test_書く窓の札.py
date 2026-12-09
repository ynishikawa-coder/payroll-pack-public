"""書く窓の札の試験（作り物の Drive だけ・本番の Drive に触らない）。

2 つの窓の取り合いで後の窓が止まる・期限切れの札は取れる・落ちた窓の札の取り直し・長い回しの延ばし・乾いた回しは札を要らない。
"""
from __future__ import annotations

import sys
import threading
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

import pytest

from drive口.作り物 import 作り物のDrive
from drive口.書く窓の札 import 札が取れない, 札の印, 札を読む, 書く窓の札, 環境の根


class 時計:
    def __init__(self, 今: float = 1_800_000_000.0) -> None:
        self.今 = 今

    def __call__(self) -> float:
        return self.今

    def 眠る(self, 秒: float) -> None:
        self.今 += 秒


def _札(口, 根, 窓, 時, **kw):
    return 書く窓の札(口, 根, 窓, 時計=時, 眠る=時.眠る, **kw)


def test_札を取ると根に窓の名といつまでが載り放すと消える():
    口, 時 = 作り物のDrive(), 時計()
    根 = 口.根を作る()
    with _札(口, 根, "窓A", 時, 長さ=600) as 札A:
        在る = 札を読む(口, 根)
        assert 在る.窓 == "窓A" and 在る.いつまで == pytest.approx(時.今 - 札A.落ち着く秒 + 600)
    assert 札を読む(口, 根) is None


def test_後から来た窓は他の窓の期限内の札を見て書かずに止まる():
    口, 時 = 作り物のDrive(), 時計()
    根 = 口.根を作る()
    札A = _札(口, 根, "窓A", 時)
    札A.取る()
    with pytest.raises(札が取れない) as e:
        _札(口, 根, "窓B", 時).取る()
    assert "窓「窓A」" in str(e.value) and "日本時間" in str(e.value)
    assert 札を読む(口, 根).窓 == "窓A"   # B は札を書き換えていない


def test_同時に読んで同時に書いた2つの窓は後に書いた窓だけが残り先の窓は止まる():
    口 = 作り物のDrive()
    根 = 口.根を作る()
    読んだ = threading.Barrier(2)
    錠 = threading.Lock()
    書いた順: list[str] = []
    元の印を書く = 口.印を書く

    class 待つ口:
        def __init__(self, 窓):
            self.窓, self.初めて = 窓, True

        def 印を読む(self, i):
            r = 口.印を読む(i)
            if self.初めて:   # 2 つの窓がどちらも空の札を読んでから書く（いちばん悪い重なり）
                self.初めて = False
                読んだ.wait(5)
            return r

        def 印を書く(self, i, k, v):
            with 錠:   # どちらが後に書いたかを記録する（後先は糸の都合で決まる）
                元の印を書く(i, k, v)
                書いた順.append(self.窓)

    結果: dict[str, object] = {}
    def 回す(窓):
        札 = 書く窓の札(待つ口(窓), 根, 窓, 落ち着く秒=0.3)
        try:
            札.取る()
            結果[窓] = "取れた"
        except 札が取れない as e:
            結果[窓] = e

    糸 = [threading.Thread(target=回す, args=(w,)) for w in ("窓A", "窓B")]
    [t.start() for t in 糸]
    [t.join(10) for t in 糸]
    後 = 書いた順[-1]
    先 = "窓A" if 後 == "窓B" else "窓B"
    assert 結果[後] == "取れた"
    assert isinstance(結果[先], 札が取れない) and "取り合いに負けた" in str(結果[先])
    assert 札を読む(口, 根).窓 == 後


def test_期限の切れた札は他の窓が取れる():
    口, 時 = 作り物のDrive(), 時計()
    根 = 口.根を作る()
    _札(口, 根, "窓A", 時, 長さ=60).取る()   # 窓A は放さずに落ちた
    時.今 += 61
    札B = _札(口, 根, "窓B", 時)
    札B.取る()
    assert 札B.持っている and 札を読む(口, 根).窓 == "窓B"


def test_落ちた窓は立ち直れば自分の札を期限内でも取り直せる():
    口, 時 = 作り物のDrive(), 時計()
    根 = 口.根を作る()
    _札(口, 根, "窓A", 時).取る()   # 落ちた（放していない）
    時.今 += 5
    立ち直り = _札(口, 根, "窓A", 時)
    立ち直り.取る()
    assert 立ち直り.持っている
    with pytest.raises(札が取れない):
        _札(口, 根, "窓B", 時).取る()


def test_長い回しは残りが半分を切ると延ばし他の窓は取れないまま():
    口, 時 = 作り物のDrive(), 時計()
    根 = 口.根を作る()
    札A = _札(口, 根, "窓A", 時, 長さ=100)
    札A.取る()
    前 = 札A.いつまで
    時.今 += 30
    札A.要れば延ばす()
    assert 札A.いつまで == 前   # 残りが半分より多い＝打たない
    時.今 += 40
    札A.要れば延ばす()
    assert 札A.いつまで == pytest.approx(時.今 + 100)
    時.今 += 90   # 最初の期限はとうに過ぎたが延ばした分で守られる
    with pytest.raises(札が取れない):
        _札(口, 根, "窓B", 時).取る()


def test_延ばす時に札を他の窓に取られていれば止まる():
    口, 時 = 作り物のDrive(), 時計()
    根 = 口.根を作る()
    札A = _札(口, 根, "窓A", 時, 長さ=60)
    札A.取る()
    時.今 += 61   # 窓A が止まっている間に期限が切れ、窓B が取った
    _札(口, 根, "窓B", 時).取る()
    with pytest.raises(札が取れない) as e:
        札A.要れば延ばす()
    assert "取られた" in str(e.value) and not 札A.持っている
    assert 札を読む(口, 根).窓 == "窓B"


def test_放す時に他の窓の札は消さない():
    口, 時 = 作り物のDrive(), 時計()
    根 = 口.根を作る()
    札A = _札(口, 根, "窓A", 時, 長さ=60)
    札A.取る()
    時.今 += 61
    _札(口, 根, "窓B", 時).取る()
    札A.放す()
    assert 札を読む(口, 根).窓 == "窓B"


def test_乾いた回しは札を取らず読むだけなら根の印は変わらない():
    口, 時 = 作り物のDrive(), 時計()
    根 = 口.根を作る()
    _札(口, 根, "窓A", 時)   # 作るだけでは取らない
    assert 札を読む(口, 根) is None and 札の印 not in 口.印を読む(根)


def test_Driveの返りが遅く落ち着く秒を越え続ければ止まる():
    口 = 作り物のDrive()
    根 = 口.根を作る()
    時 = 時計()

    class 遅い口:
        def 印を読む(self, i):
            return 口.印を読む(i)

        def 印を書く(self, i, k, v):
            時.今 += 5
            口.印を書く(i, k, v)

    with pytest.raises(札が取れない) as e:
        書く窓の札(遅い口(), 根, "窓A", 時計=時, 眠る=時.眠る, 落ち着く秒=2).取る()
    assert "越えた" in str(e.value)


def test_札を置く根が環境に無ければ止まる(monkeypatch):
    monkeypatch.delenv("PAYROLL_WRITE_LOCK_ROOT_ID", raising=False)
    monkeypatch.setenv("PAYROLL_OFFICE_ROOT_ID", "事務所の根")   # 事務所の根が在っても札の置き場へ代えない
    with pytest.raises(札が取れない):
        環境の根()


def test_長すぎる窓の名は札の印に収まらないので作る時に止まる():
    口 = 作り物のDrive()
    with pytest.raises(ValueError):
        書く窓の札(口, 口.根を作る(), "窓" * 40)


def test_包んだ口は乾いた回しで札を取らず書く呼びで取り2つ目の窓の書きは書く前に止まる():
    from drive口.書く窓の札 import 札を持つ口
    口, 時 = 作り物のDrive(), 時計()
    根 = 口.根を作る()
    フォルダ = 口.フォルダを作る(根, "子")
    A = 札を持つ口(口, 根を返す=lambda: 根, 窓="窓A", 時計=時, 眠る=時.眠る)
    B = 札を持つ口(口, 根を返す=lambda: 根, 窓="窓B", 時計=時, 眠る=時.眠る)
    A.印を読む(フォルダ)   # 読む面は札を取らない
    assert A.札() is None and 札を読む(口, 根) is None
    A.印を書く(フォルダ, "a", "1")
    assert A.札().持っている and 札を読む(口, 根).窓 == "窓A"
    with pytest.raises(札が取れない):
        B.印を書く(フォルダ, "a", "2")
    assert 口.印を読む(フォルダ)["a"] == "1"   # 後の窓は書いていない
    A._放す()
    B.印を書く(フォルダ, "a", "2")
    assert 口.印を読む(フォルダ)["a"] == "2"


def test_記録する口の内に包んだ札は書きも隠れた消しも他の窓の札を見てから通す():
    """実の口の並び（記録する口 → 札を持つ口 → 実の口）で、後の窓の書き・まとめ消しは Drive を変える前に止まる。"""
    from drive口 import 記録する口
    from drive口.書く窓の札 import 札を持つ口
    口, 時 = 作り物のDrive(), 時計()
    根 = 口.根を作る()
    フォルダ = 口.フォルダを作る(根, "子")
    A = 記録する口(札を持つ口(口, 根を返す=lambda: 根, 窓="窓A", 時計=時, 眠る=時.眠る), "試験A")
    B = 記録する口(札を持つ口(口, 根を返す=lambda: 根, 窓="窓B", 時計=時, 眠る=時.眠る), "試験B")
    A.印を書く(フォルダ, "a", "1")
    assert 札を読む(口, 根).窓 == "窓A"
    with pytest.raises(札が取れない):
        B.印を書く(フォルダ, "a", "2")
    with pytest.raises(札が取れない):
        B._行をまとめて消す("どれでも", "タブ", [(2, ["x"])])   # 札で止まる＝実の口の消しまで届かない
    assert 口.印を読む(フォルダ)["a"] == "1"


def test_命令の終わりは書いた記録を書き出してから札を放し根に札を残さない(monkeypatch):
    """drive口.開く と同じ並び（札を持つ口 を作る→外の 記録する口 の書き出しを atexit に載せる）で、終わりの順を回す。"""
    import atexit
    from drive口 import 記録する口
    from drive口.書く窓の札 import 札を持つ口
    載せた = []
    monkeypatch.setattr(atexit, "register", lambda f, *a, **k: 載せた.append(f) or f)
    口, 時 = 作り物のDrive(), 時計()
    根 = 口.根を作る()
    フォルダ = 口.フォルダを作る(根, "子")
    A = 記録する口(札を持つ口(口, 根を返す=lambda: 根, 窓="窓A", 時計=時, 眠る=時.眠る), "試験A")
    atexit.register(A.終わりに書き出す)   # 開く が載せるのと同じ（包みを作った後）
    A.根を決める(根)
    A.印を書く(フォルダ, "a", "1")
    assert A.待ちの数() == 1 and 札を読む(口, 根).窓 == "窓A"
    for f in reversed(載せた):   # atexit は後に載せた物から回す
        f()
    assert A.待ちの数() == 0   # 書いた記録は書き出せた（札を持ったまま）
    assert 札を読む(口, 根) is None   # 書き出しの後に放した＝根に札を残さない
    B = 札を持つ口(口, 根を返す=lambda: 根, 窓="窓B", 時計=時, 眠る=時.眠る)
    B.印を書く(フォルダ, "a", "2")   # 次の窓はすぐ書ける
    assert 口.印を読む(フォルダ)["a"] == "2"


def test_落ち着く秒を越え続けて止まった時は自分の書いた札を残さない():
    口 = 作り物のDrive()
    根 = 口.根を作る()
    時 = 時計()

    class 遅い口:
        def 印を読む(self, i):
            return 口.印を読む(i)

        def 印を書く(self, i, k, v):
            時.今 += 5
            口.印を書く(i, k, v)

    with pytest.raises(札が取れない):
        書く窓の札(遅い口(), 根, "窓A", 時計=時, 眠る=時.眠る, 落ち着く秒=2).取る()
    assert 札を読む(口, 根) is None   # 他の窓は待たずに取れる


def test_札を書いた後の眠りや読み直しで落ちても自分の札を残さず他の窓が取れる():
    # 前: 札を書いた後の 眠る・読み直しで落ちる（Ctrl-C・Drive の落ち）と、自分の札が 長さ の間残り、他の窓を止めた
    # 後: 書いた後に落ちたら自分の札を空にしてから元の赤を上げる
    口, 時 = 作り物のDrive(), 時計()
    根 = 口.根を作る()

    def 落ちる眠り(秒):
        raise KeyboardInterrupt

    with pytest.raises(KeyboardInterrupt):
        書く窓の札(口, 根, "窓A", 時計=時, 眠る=落ちる眠り).取る()
    assert 札を読む(口, 根) is None
    _札(口, 根, "窓B", 時).取る()
    assert 札を読む(口, 根).窓 == "窓B"


def test_書きが遅くやり直す時の読み直しで落ちても自分の札を残さない():
    # 前: 書きが遅くてやり直しに入ると、次の回の頭の読み直しは守りの外で、そこで落ちると自分の札が 長さ の間残った
    # 後: 札を書いた後は 取る を出るどの道でも自分の札を空にしてから元の赤を上げる
    口, 時 = 作り物のDrive(), 時計()
    根 = 口.根を作る()
    読んだ数 = 0

    class 遅く落ちる口:
        def 印を読む(self, i):
            nonlocal 読んだ数
            読んだ数 += 1
            if 読んだ数 == 2:   # 1 回目の書きが遅かった後の読み直し
                raise KeyboardInterrupt
            return 口.印を読む(i)

        def 印を書く(self, i, k, v):
            時.今 += 5
            口.印を書く(i, k, v)

    with pytest.raises(KeyboardInterrupt):
        書く窓の札(遅く落ちる口(), 根, "窓A", 時計=時, 眠る=時.眠る, 落ち着く秒=2).取る()
    assert 札を読む(口, 根) is None
    _札(口, 根, "窓B", 時).取る()
    assert 札を読む(口, 根).窓 == "窓B"


def test_作り物のDriveは実のDriveと同じく決まりを外れた印の鍵と長すぎる印を拒む():
    """Google は appProperties の鍵の字（a-z A-Z 0-9 と .!@$%^&*()-_/）を外れると 403 で拒む。作り物も同じ所で拒む。"""
    from drive口 import 印が拒まれる
    口 = 作り物のDrive()
    根 = 口.根を作る()
    for 鍵 in ("書く窓の札", "給与のパック_移す元", "a b", "a:b"):
        with pytest.raises(印が拒まれる):
            口.印を書く(根, 鍵, "1")
    with pytest.raises(印が拒まれる):
        口.印を書く(根, "a", "あ" * 42)   # 鍵 1 + 値 126 bytes = 127 は 124 を越える
    口.印を書く(根, "a", "あ" * 41)   # 鍵 1 + 値 123 bytes = 124 はちょうど収まる
    assert 口.印を読む(根) == {"a": "あ" * 41}


def test_札の印はASCIIの鍵で書けて読める():
    from drive口 import 印の鍵の字
    assert set(札の印) <= 印の鍵の字
    口, 時 = 作り物のDrive(), 時計()
    根 = 口.根を作る()
    with _札(口, 根, "窓A", 時):
        assert 札の印 in 口.印を読む(根) and 札を読む(口, 根).窓 == "窓A"


def test_根に古い日本語の鍵の札が残っていても読みは壊れず取る放すが動き古い鍵は消さない():
    口, 時 = 作り物のDrive(), 時計()
    根 = 口.根を作る()
    古い = {"書く窓の札": "窓Z|9999999999"}
    口.物[根]["印"] = dict(古い)   # 古い版が置いた形（作り物の口は日本語の鍵を拒むので直に置く）
    assert 札を読む(口, 根) is None   # 古い鍵は読まない（他の窓の札と見ない）
    with _札(口, 根, "窓A", 時):
        assert 札を読む(口, 根).窓 == "窓A"
    assert 札を読む(口, 根) is None
    assert {k: v for k, v in 口.印を読む(根).items() if k != 札の印} == 古い   # 消さない
