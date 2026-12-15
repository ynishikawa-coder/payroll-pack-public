"""問いの輪の部品の唯一の置き場（docs/設計/問いの輪.md）: 種の形・範囲・問いの鍵・問いの状態を出す関数。

輪の段（① 集める・② 潰す・③ 聞く・④ 書き戻す）の口は、ここの形を写さずに import する。
- 種: 1 つの形（誰・項目・期間・なぜ要るか・生まれた口）。どの口で生まれた種も同じ形で ① に集まる。
- 範囲: 種と問いが持つ 誰×項目×期間 の組。1_問い の「範囲」の列が正本（前提の「まとめた」へ写さない）。
- 問いの鍵: 範囲の組から決まる字。② c の寄せと ③ b の中の輪の「変わらなくなったか」は、この鍵の組で比べる。
- 状態: 列に持たず、読む時に 取り下げ の列・リンク・範囲の網の空きから出す（§4 の 4 つ）。

コードはここで値を見当で埋めない。網が埋まったかは呼び手が網の読み口（設問.まとめる と同じ）から渡す。
"""
from __future__ import annotations

import functools
import hashlib
import json
from dataclasses import dataclass
from typing import Callable, Iterable

from 初期設定 import 型の口 as _型

# 段（誰の段）の字。答えを書く段と同じ。
段たち = ("会社", "勤務の型", "人")

# 種が生まれた口（設計書 §2 ① の元）。
生まれた口たち = ("網の空き", "会社の決まりの空き", "資料の食い違い")

# §4 の状態の字の正本は型（1_問い の 状態 の選べる値・この並び）＝ここで直書きしない。
状態たち = _型.問いの状態たち()
まだ聞いていない, 聞いている, 答えた, 取り下げ = 状態たち

# 取り下げの訳（「答えた」は訳に使わない＝答えた問いは差し替えでページから外すだけ）。
取り下げの訳たち = ("要らなくなった", "重なり", "出し直し", "問いの誤り")

# 1_問い の 取り下げ の列は問いが閉じた印の正本（「YYYY-MM-DD 訳」）。取り下げの訳のほかに、問いの鍵つきの答えを
# `月次/口.py 答えの行を組む` が組む書く手順の中で書く 答えを書いた が在る（閉じた＝答えた・取り下げではない）。
# 範囲が網の外の名（差引支給額 など）の問いは網が埋まらず 答えた にならないので、書いた事を印にする（docs/設計/問いの輪.md §4）。
答えを書いた訳 = "答えを書いた"


def 閉じた印の訳(取り下げの字: str) -> str:
    """取り下げ の列の字（「YYYY-MM-DD 訳」・「YYYY-MM-DD 訳：補足」）→ 訳の種類（頭の日と補足を外した字）。空は空。"""
    s = str(取り下げの字 or "").strip()
    parts = s.split(maxsplit=1)
    if parts and len(parts[0]) == 10 and parts[0][4] == "-" and parts[0][7] == "-":
        s = parts[1] if len(parts) > 1 else ""
    return s.replace(":", "：").split("：", 1)[0].strip()


def 答えを書いて閉じたか(取り下げの字: str) -> bool:
    """取り下げ の列が 答えの行を組む の手順が書いた閉じた印か（閉じた問い＝答えた）。"""
    return 閉じた印の訳(取り下げの字) == 答えを書いた訳


def _月(v) -> str:
    """YYYY-MM の字にする（YYYYMM・YYYY-MM-DD も受ける）。空は空。"""
    s = str(v or "").strip().replace("/", "-")
    if not s:
        return ""
    if len(s) == 6 and s.isdigit():
        s = f"{s[:4]}-{s[4:]}"
    s = s[:7]
    if len(s) != 7 or s[4] != "-" or not (s[:4] + s[5:]).isdigit() or not 1 <= int(s[5:]) <= 12:
        raise ValueError(f"月は YYYY-MM で渡す＝{v!r}")
    return s


@dataclass(frozen=True)
class 誰:
    段: str      # 会社・勤務の型・人
    対象: str    # 会社段は「会社」・勤務の型は型の名・人は社員の NO

    def __post_init__(self):
        if self.段 not in 段たち:
            raise ValueError(f"誰の段は {'・'.join(段たち)} のどれか＝{self.段!r}")
        if self.段 == "会社":
            object.__setattr__(self, "対象", "会社")
        elif not str(self.対象 or "").strip():
            raise ValueError(f"{self.段} の誰には対象が要る")
        else:
            object.__setattr__(self, "対象", str(self.対象).strip())


@dataclass(frozen=True)
class 期間:
    """効く月の始め〜終わり（YYYY-MM）。終わりが空＝その月から続く（会社の決まり）。"""
    始め: str
    終わり: str = ""

    def __post_init__(self):
        始, 終 = _月(self.始め), _月(self.終わり)
        if not 始:
            raise ValueError("期間には始めの月が要る")
        if 終 and 終 < 始:
            raise ValueError(f"期間の終わり {終} が始め {始} より前")
        object.__setattr__(self, "始め", 始)
        object.__setattr__(self, "終わり", 終)

    def 重なるか(self, o: "期間") -> bool:
        return (not self.終わり or o.始め <= self.終わり) and (not o.終わり or self.始め <= o.終わり)


@functools.lru_cache(maxsize=None)
def 会社だけの項目か(項目: str) -> bool:
    """項目の置ける段（項目.json の 段）が 会社 だけか（勤務の型 にも 人 にも置けない＝会社の決まり）。項目でない名は False。"""
    try:
        置ける = set(_型.項目(str(項目).strip()).get("段") or ())
    except (KeyError, ValueError):
        return False
    return "会社" in 置ける and not 置ける & {"勤務の型", "人"}


def 答える誰(段: str, 対象: str, 項目: str) -> 誰:
    """範囲の誰を、その項目の答えを書ける段で決める 1 か所。会社だけに置く項目（`会社だけの項目か`）は、止まった人・型の
    範囲で渡されても 会社 の誰にする（会社の決まりは人が違っても同じ 1 つの問い・答えは会社の段の 1 行）。ほかは渡したまま。"""
    if 段 != "会社" and 会社だけの項目か(項目):
        return 誰("会社", "会社")
    return 誰(段, 対象)


@dataclass(frozen=True)
class 範囲:
    """網の欄 1 つ（誰×項目×期間）。問いは必ず網の欄に結ぶ。誰は `答える誰` で答えを書ける段に置く（会社だけの項目は会社）＝
    寄るか・範囲の組・問いの鍵 はどれもこの誰で比べる（人ごとの範囲で同じ会社の決まりを別の問いにしない）。"""
    誰: 誰
    項目: str
    期間: 期間

    def __post_init__(self):
        if not str(self.項目 or "").strip():
            raise ValueError("範囲には項目が要る")
        object.__setattr__(self, "項目", str(self.項目).strip())
        object.__setattr__(self, "誰", 答える誰(self.誰.段, self.誰.対象, self.項目))

    def 寄るか(self, o: "範囲") -> bool:
        """② c: 誰・項目が同じで期間が重なれば同じ問いに寄せる。"""
        return self.誰 == o.誰 and self.項目 == o.項目 and self.期間.重なるか(o.期間)

    def 覆うか(self, o: "範囲") -> bool:
        """誰・項目が同じで、この期間が o の期間を含む（o の答えはこの欄の答えで決まる＝o の問いはこの問いに寄せる）。"""
        return (self.誰 == o.誰 and self.項目 == o.項目 and self.期間.始め <= o.期間.始め
                and (not self.期間.終わり or bool(o.期間.終わり) and o.期間.終わり <= self.期間.終わり))

    def 字(self) -> dict:
        return {"段": self.誰.段, "対象": self.誰.対象, "項目": self.項目,
                "始め": self.期間.始め, "終わり": self.期間.終わり}


@dataclass(frozen=True)
class 種:
    """① で集める 1 つの形。毎回作り直す（どこにも書かない）。"""
    誰: 誰
    項目: str
    期間: 期間
    なぜ要るか: str
    生まれた口: str

    def __post_init__(self):
        if not str(self.なぜ要るか or "").strip():
            raise ValueError("種には なぜ要るか が要る")
        if self.生まれた口 not in 生まれた口たち:
            raise ValueError(f"種の生まれた口は {'・'.join(生まれた口たち)} のどれか＝{self.生まれた口!r}")
        範囲(self.誰, self.項目, self.期間)   # 項目の空を照らす

    @property
    def 範囲(self) -> 範囲:
        return 範囲(self.誰, self.項目, self.期間)


def 範囲を並べる(範囲たち: Iterable[範囲]) -> tuple[範囲, ...]:
    """重ねを除き、決まった並びにする（鍵と列の字はこの並びで作る）。"""
    return tuple(sorted(set(範囲たち), key=lambda r: tuple(r.字().values())))


def 範囲の字(範囲たち: Iterable[範囲]) -> str:
    """1_問い の「範囲」の列に書く字（JSON 配列）。"""
    return json.dumps([r.字() for r in 範囲を並べる(範囲たち)], ensure_ascii=False, separators=(",", ":"))


def 範囲を読む(字: str) -> tuple[範囲, ...]:
    """1_問い の「範囲」の列を読む。空は空の組（範囲の無い古い問い＝実行計画で付け直す）。"""
    if not str(字 or "").strip():
        return ()
    v = json.loads(字)
    if not isinstance(v, list):
        raise ValueError("範囲の列は JSON の配列")
    out = []
    for i, r in enumerate(v, 1):
        if not isinstance(r, dict) or set(r) - {"段", "対象", "項目", "始め", "終わり"}:
            raise ValueError(f"範囲の {i} 個目は 段・対象・項目・始め・終わり で渡す")
        out.append(範囲(誰(r.get("段", ""), r.get("対象", "")), r.get("項目", ""), 期間(r.get("始め", ""), r.get("終わり", ""))))
    return 範囲を並べる(out)


def 問いの鍵(範囲たち: Iterable[範囲]) -> str:
    """範囲の組から決まる鍵（同じ範囲の組なら同じ鍵）。文の字では鍵を作らない。"""
    rs = 範囲を並べる(範囲たち)
    if not rs:
        raise ValueError("範囲の無い問いに鍵は作らない（問いは必ず網の欄に結ぶ）")
    return "Q" + hashlib.sha256(範囲の字(rs).encode("utf-8")).hexdigest()[:12]


def 状態(取り下げの字: str, リンク: str, 範囲たち: Iterable[範囲], 埋まったか: Callable[[範囲], bool]) -> str:
    """§4 の 4 つの状態を出す（列に持たない）。

    - 取り下げ の列が 答えを書いた の印 → 答えた（問いの鍵つきの答えを書いた時に閉じた）
    - 取り下げ の列がほかの字で空でない → 取り下げ
    - リンクあり＋範囲の網が全部埋まった → 答えた
    - リンクあり＋網に空きが残る → 聞いている
    - リンク無し → まだ聞いていない
    埋まったか は呼び手が網の読み口（マスタ・確定した勤怠）から渡す。11_調べの記録 に行があるかでは決めない。"""
    if str(取り下げの字 or "").strip():
        return 答えた if 答えを書いて閉じたか(取り下げの字) else 取り下げ
    if not str(リンク or "").strip():
        return まだ聞いていない
    rs = 範囲を並べる(範囲たち)
    if rs and all(埋まったか(r) for r in rs):
        return 答えた
    return 聞いている
