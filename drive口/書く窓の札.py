"""書く窓の札: 鍵 1 つに書く窓は 1 つ（オーナーの決定）を、別の機械（container）の窓どうしでも止める口。

前の守りは機械の一時の場所の錠（_google.共有の記録の道）だけで、別の container の窓どうしは見えなかった＝2 つの窓が
同じ鍵で同時に書き、429 と食い違いが出た。札は Drive の上（事務所の根のフォルダの印）に置く＝同じ Drive を書く窓は
どの機械からでも同じ札を見る。

- 札の中身は 2 つ: 窓の名・いつまで（UTC）。印の鍵は 札の印 の 1 つ（値は「いつまで|窓の名」）。
- 書く回しの頭で 取る、終わりで 放す。読むだけの回し（乾いた回し）は札を要らない（取らない）。
- 他の窓の札が期限内で在れば、書かずに 札が取れない で止め、どの窓がいつまで書いているかを言う。
- 期限切れの札は取ってよい。同じ窓の名の札（落ちた後に立ち直った同じ窓）はすぐ取り直してよい。
- 長い回しは 要れば延ばす を書くたびに呼ぶ（残りが長さの半分を切れば延ばす）。延ばす時に札が他の窓の物なら止める。

取り合い: Drive の印は「比べてから書く」（条件つきの書き）を持たない。そこで 読む→書く→落ち着く秒 待つ→読み直す とし、
読んでから書き終えるまでが 落ち着く秒 を越えた時は書き直しから やり直す。2 つの窓が同時に書いても、読み直しで札に
残っているのは後に書いた窓だけ＝先に書いた窓は読み直しで負けを知って止まる（後の窓が先の窓の読み直しより後に書く事は、
後の窓の読みが先の窓の書きより前で、読みから書きまでが 落ち着く秒 より短いので起きない）。

札の置き場は鍵ごとに 1 つ（命令が書く根ごとではない）: 決定は「鍵 1 つに書く窓は 1 つ」で、429 の枠も鍵ごと＝写し
（出口/出す.py --写しを作る）を書く窓も、同じ鍵なら本番を書く窓と同じ 1 つの札を取り合う。
その 1 つの置き場は、鍵と一緒に給与の窓の環境が渡す札のフォルダ（環境の変数 PAYROLL_WRITE_LOCK_ROOT_ID・
drive口.札の根の変数名の既定）＝repo に置かない。事務所の根とは分ける（写しへ書く回しも本番の根を渡さずに札を取る）。
環境に札のフォルダが無い窓は書かずに止める（事務所の根・写しのフォルダへ代わりに置かない）。
訳に id・鍵の値を入れない（窓の名と時刻だけ）。
"""
from __future__ import annotations

import os
import time
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone

札の印 = "payroll_write_lock"   # 事務所の根のフォルダの印（appProperties）の鍵（字は drive口.印の鍵の字 だけ＝日本語は Google が 403 で拒む）
長さの既定 = 600.0   # 秒。取ってから・延ばしてから、この秒の間は他の窓が取れない
落ち着く秒の既定 = 2.0   # 書いてから読み直すまで待つ秒（同時に書いた窓どうしの後先を決める）
_日本 = timezone(timedelta(hours=9))
_隠れた消し = ("_行を消す", "_タブを消す", "_行をまとめて消す", "_列を消す")   # 書く面の外で Drive を変える実の口の消し（消しを開く が呼ぶ）


class 札が取れない(RuntimeError):
    """他の窓が同じ Drive を書いている（札が期限内で在る・取り合いに負けた・持っていた札を他の窓に取られた）＝書かずに止める。"""


@dataclass(frozen=True)
class 札:
    窓: str
    いつまで: float   # UTC の秒（epoch）


def _日本の時刻(秒: float) -> str:
    return datetime.fromtimestamp(秒, _日本).strftime("%Y-%m-%d %H:%M 日本時間")


def _値にする(窓: str, いつまで: float) -> str:
    return datetime.fromtimestamp(いつまで, timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ") + "|" + 窓


def 札を読む(口, 根id: str) -> 札 | None:
    """根の印から札を読む（無い・空・形の読めない物は None＝札は無い。札を書くのはこの file だけ）。"""
    値 = (口.印を読む(根id) or {}).get(札の印, "")
    時, 区切り, 窓 = 値.partition("|")
    if not 区切り or not 窓:
        return None
    try:
        いつまで = datetime.strptime(時, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc).timestamp()
    except ValueError:
        return None
    return 札(窓, いつまで)


def 窓の名() -> str:
    """札に書く窓の名: 書いた記録と同じ窓の名（drive口.今の窓）・無ければ機械の名と process の番号。"""
    from drive口 import 今の窓
    import socket
    return 今の窓() or f"{socket.gethostname()}-{os.getpid()}"


def 環境の根() -> str:
    """札を置くフォルダの id を環境の変数（drive口.札の根の変数名の既定）から受け取る。事務所の根とは分ける＝写しへ書く回しも
    本番の根を渡さずに札を取れる。空か無ければ 札が取れない（事務所の根・写しのフォルダへは置かない＝書かずに止める）。"""
    from drive口 import 札の根の変数名の既定, 根を伏せる
    v = os.environ.get(札の根の変数名の既定, "").strip()
    if not v:
        raise 札が取れない(f"書く窓の札を置くフォルダが無い（環境の変数 {札の根の変数名の既定} が空か無い）＝書かずに止める")
    根を伏せる.覚える(v)
    return v


class 書く窓の札:
    """1 つの書く回しが持つ札。with で使えば頭で取り、終わりで放す。"""

    def __init__(self, 口, 根id: str, 窓: str | None = None, *, 長さ: float = 長さの既定,
                 落ち着く秒: float = 落ち着く秒の既定, 時計=None, 眠る=None, 試す数: int = 3) -> None:
        self._口, self._根 = 口, 根id
        self.窓 = 窓 or 窓の名()
        from drive口 import 印の上限, 印の外れ
        if 印の外れ(札の印, _値にする(self.窓, 0)):
            raise ValueError(f"窓の名が長すぎて札の印に収まらない（Drive の印は鍵と値で {印の上限} bytes まで）")
        self.長さ, self.落ち着く秒, self.試す数 = 長さ, 落ち着く秒, 試す数
        self._時計 = 時計 or time.time
        self._眠る = 眠る or time.sleep
        self.持っている = False
        self.いつまで = 0.0

    def _止める(self, 在る: 札, 何: str) -> 札が取れない:
        return 札が取れない(f"{何}: 窓「{在る.窓}」が同じ Drive を {_日本の時刻(在る.いつまで)} まで書いている"
                           "（鍵 1 つに書く窓は 1 つ）＝書かずに止める。その窓の回しが終わるか、札の期限が切れてから同じ命令を打ち直す")

    def 取る(self) -> None:
        """札を取る。他の窓の札が期限内で在れば・取り合いに負ければ 札が取れない で止める（何も書かない）。"""
        if self.持っている:
            self.要れば延ばす()
            return
        書いた = False
        try:
            for _ in range(self.試す数):
                読んだ時 = self._時計()
                在る = 札を読む(self._口, self._根)
                if 在る is not None and 在る.窓 != self.窓 and 在る.いつまで > 読んだ時:
                    raise self._止める(在る, "書く窓の札が取れない")
                いつまで = 読んだ時 + self.長さ
                書いた = True
                self._口.印を書く(self._根, 札の印, _値にする(self.窓, いつまで))
                if self._時計() - 読んだ時 >= self.落ち着く秒:
                    continue   # 読んでから書き終えるまでが長すぎた＝その間に他の窓が読んで書いたかもしれない。読み直しからやり直す
                self._眠る(self.落ち着く秒)
                後 = 札を読む(self._口, self._根)
                if 後 is None or 後.窓 != self.窓:
                    raise self._止める(後 or 札("（読めない）", いつまで), "書く窓の札の取り合いに負けた")
                self.持っている, self.いつまで = True, 後.いつまで
                return
            raise 札が取れない(f"書く窓の札を {self.試す数} 回書いても、読んでから書き終えるまでが {self.落ち着く秒:g} 秒を越えた"
                               "（Drive の返りが遅い）＝書かずに止める。少し後に同じ命令を打ち直す")
        except BaseException:
            # 一度でも札を書いた（かもしれない）後に、どこで落ちても（眠りの中断・やり直しの読みの落ち・遅さで止まる）
            # 自分の札を 長さ の間残して他の窓を止めない。取る を出る道は全部この 1 か所を通る
            if 書いた:
                try:
                    self._自分の札なら空にする()
                except Exception:  # noqa: BLE001 — 空にできなくても札は期限で切れる。元の赤を隠さない
                    pass
            raise

    def 延ばす(self) -> None:
        """札の期限を今から 長さ 先へ延ばす。札が他の窓の物になっていれば 札が取れない で止める（書く前に止まる）。"""
        if not self.持っている:
            raise 札が取れない("書く窓の札を持っていない（取る の前に延ばした）＝書かずに止める")
        在る = 札を読む(self._口, self._根)
        if 在る is None or 在る.窓 != self.窓:
            self.持っている = False
            raise self._止める(在る or 札("（無い）", 0), "書く窓の札を他の窓に取られた・消えた")
        いつまで = self._時計() + self.長さ
        self._口.印を書く(self._根, 札の印, _値にする(self.窓, いつまで))
        self.いつまで = いつまで

    def 要れば延ばす(self) -> None:
        """書く前に毎回呼ぶ: 持っていなければ取り、残りが 長さ の半分を切っていれば延ばす（打つ頼みは要る時だけ）。"""
        if not self.持っている:
            self.取る()
        elif self.いつまで - self._時計() < self.長さ / 2:
            self.延ばす()

    def 放す(self) -> None:
        """札を放す（自分の札の時だけ空にする・他の窓の札は触らない）。"""
        if not self.持っている:
            return
        self.持っている = False
        self._自分の札なら空にする()

    def _自分の札なら空にする(self) -> None:
        在る = 札を読む(self._口, self._根)
        if 在る is not None and 在る.窓 == self.窓:
            self._口.印を書く(self._根, 札の印, "")

    def __enter__(self) -> 書く窓の札:
        self.取る()
        return self

    def __exit__(self, *_) -> None:
        try:
            self.放す()
        except Exception:  # noqa: BLE001 — 放せなくても札は期限で切れる。回しの赤を隠さない
            pass


class 札を持つ口:
    """実の口を包み、書く面（drive口.書く面）の呼びの前に毎回 札.要れば延ばす を呼ぶ口（読む面はそのまま渡す）。

    札は最初の書く呼びで取る＝読むだけの回し（乾いた回し）は札を取らない・根の印も読まない。札の印を書くのは包んだ実の口
    （この包みを通らない）＝札を取るために札を取りに行って回り続けない。札は process の終わり（atexit）で放す。
    放しの atexit は包む時（作る時）に載せる＝外の 記録する口 の書き出し（drive口.開く が後に載せる）より後に回る
    （atexit は後に載せた物から回す）＝書いた記録を書き出してから札を放す（放した後に書き出しが札を取り直して残さない）。
    根は 根を返す（既定は環境の根）から最初の書く呼びで受け取る＝根が無ければ書かずに止める。
    """

    def __init__(self, 口, *, 根を返す=None, 窓: str | None = None, **札の設定) -> None:
        self._口 = 口
        self._根を返す = 根を返す or 環境の根
        self._窓, self._札の設定 = 窓, 札の設定
        self._札: 書く窓の札 | None = None
        import atexit
        atexit.register(self._放す)

    def 札(self) -> 書く窓の札 | None:
        return self._札

    def _書く前(self) -> None:
        if self._札 is None:
            self._札 = 書く窓の札(self._口, self._根を返す(), self._窓, **self._札の設定)
        self._札.要れば延ばす()

    def _放す(self) -> None:
        if self._札 is not None:
            try:
                self._札.放す()
            except Exception:  # noqa: BLE001 — 放せなくても札は期限で切れる（終わりの赤で回しの結果を隠さない）
                pass

    def __getattr__(self, 名):
        if 名 in ("_口", "_札"):
            raise AttributeError(名)
        元 = getattr(self._口, 名)
        from drive口 import 書く面
        if 名 not in 書く面 + _隠れた消し or not callable(元):
            return 元

        def 札を見てから書く(*args, **kw):
            self._書く前()
            return 元(*args, **kw)
        return 札を見てから書く
