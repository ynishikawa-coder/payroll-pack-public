"""作り物のDrive — 記憶の中だけで Drive口 を満たす（試験用。実の id・鍵を持たない）。"""
from __future__ import annotations

import copy
import itertools

from drive口 import (終わりまで, 見出しの幅に揃える, Googleの物は読めない, シートは読めない, 同じ中身, 同じ行, 字にする, 新しいタブの格子, 消さない, 版が違う, 見つからない,
                    塊に割る, 書いた所が同じか, 印が拒まれる, 印の外れ, 行たちを照らす, 読み直しが違う, 途中まで書いた, 約束の名)

フォルダのmime = "application/vnd.google-apps.folder"
シートのmime = "application/vnd.google-apps.spreadsheet"
格子の既定 = 新しいタブの格子


class 格子の外(ValueError):
    """実の Sheets が 400「exceeds grid limits」で拒む書き（格子の外のセル）を、作り物も黙って広げずに拒む。"""


def _字(c) -> str:
    """実の口の セルの字 と同じ読み（セルを書く で置いた数・真偽も 表を読む には字で見える）。"""
    if c is None:
        return ""
    if isinstance(c, bool):
        return "TRUE" if c else "FALSE"
    if isinstance(c, float) and c.is_integer():
        return str(int(c))
    return str(c)


def _種(c) -> str:
    if isinstance(c, bool):
        return "真偽"
    if isinstance(c, (int, float)):
        return "数"
    if c in ("", None):
        return ""
    return "式" if str(c).startswith("=") else "字"


_数える口 = frozenset(約束の名() | {"_行を消す", "_タブを消す", "_行をまとめて消す", "_列を消す"})   # 呼びの数を数える口＝Drive口 の面と隠れた消し


class 作り物のDrive:
    """呼びの数: 外から呼ばれた Drive口 の口の数（口の中で別の口を呼んでも数えない＝実の口の頼みの数に近い）。
    まとめ書きは塊ごとにも「表へまとめて書く の塊」で数える。試験が 呼びの数() で前→後を見る（増えたら赤）。"""

    def __getattribute__(self, 名):
        v = object.__getattribute__(self, 名)
        if 名 not in _数える口 or not callable(v):
            return v
        包みたち = object.__getattribute__(self, "__dict__").setdefault("_包みたち", {})
        元 = getattr(v, "__func__", v)
        在る = 包みたち.get(名)
        if 在る is not None and 在る[0] is 元:   # 同じ口は同じ包みを返す（getattr を 2 度引いて比べても等しい）
            return 在る[1]
        def 数えて呼ぶ(*a, **k):
            d = self.__dict__
            if d.get("_深さ", 0) == 0:
                呼び = d.setdefault("_呼び", {})
                呼び[名] = 呼び.get(名, 0) + 1
            d["_深さ"] = d.get("_深さ", 0) + 1
            try:
                return v(*a, **k)
            finally:
                d["_深さ"] -= 1
        包みたち[名] = (元, 数えて呼ぶ)
        return 数えて呼ぶ

    def 呼びの数(self) -> dict[str, int]:
        """口ごとの呼びの数（写し）。"""
        return dict(self.__dict__.get("_呼び", {}))

    def 呼びを数え直す(self) -> None:
        """呼びの数を 0 から数え直す（試験が組み立ての呼びを外して、見たい所だけを数える）。"""
        self.__dict__["_呼び"] = {}

    def _塊を数える(self) -> None:
        呼び = self.__dict__.setdefault("_呼び", {})
        呼び["表へまとめて書く の塊"] = 呼び.get("表へまとめて書く の塊", 0) + 1

    def __init__(self) -> None:
        self._番号 = itertools.count(1)
        self._作った順 = itertools.count(1)   # createdTime の元（作った順に増える）
        self.物: dict[str, dict] = {}  # id → {"id","name","mimeType","親","版","中身" or "タブ"}
        self.版の履歴: dict[str, list[dict]] = {}  # id → [{"いつ","誰"}]（作る・変えるたびに 1 つ・実の revisions と同じ形）
        self.誰 = "作り物の道具"   # 版の履歴の「誰」（試験が人の手の書き込みを作る時に替える）
        self.時計 = None   # 版の履歴の「いつ」を返す関数（None なら今の日本の時刻）

    # 試験で組む時の手伝い
    def _新しいid(self) -> str:
        return f"作り物-{next(self._番号)}"

    def _作った時(self) -> str:
        """作った順に増える ISO の時刻の字（実の Drive の createdTime と同じ形・字の順＝作った順）。"""
        from datetime import datetime, timedelta, timezone
        n = next(self._作った順)
        return (datetime(2000, 1, 1, tzinfo=timezone.utc) + timedelta(seconds=n)).strftime("%Y-%m-%dT%H:%M:%S.000Z")

    def 根を作る(self, 名: str = "根", *, 共有ドライブ: bool = False) -> str:
        """親の無い根（共有ドライブ=True は共有ドライブの頭＝親を読む の ドライブ が自分の id・既定はマイドライブの根＝ドライブ None）。"""
        i = self._新しいid()
        self.物[i] = {"id": i, "name": 名, "mimeType": フォルダのmime, "親": None, "版": 1}
        if 共有ドライブ:
            self.物[i]["共有ドライブ"] = True
        self._履歴を足す(i)
        return i

    def _履歴を足す(self, i: str) -> None:
        from datetime import datetime
        from zoneinfo import ZoneInfo
        今 = self.時計() if self.時計 else datetime.now(ZoneInfo("Asia/Tokyo"))
        self.版の履歴.setdefault(i, []).append({"いつ": 今.isoformat(timespec="seconds"), "誰": self.誰})

    def _作る(self, 親id: str, 名: str, mime: str, **他) -> str:
        if 親id not in self.物:
            raise 見つからない("親が無い")
        i = self._新しいid()
        self.物[i] = {"id": i, "name": 名, "mimeType": mime, "親": 親id, "版": 1, "createdTime": self._作った時(), **他}
        self._履歴を足す(i)
        return i

    def _変えた(self, i: str) -> None:
        """実の Drive の version と同じく、変わるたびに版を 1 つ増やす。"""
        self.物[i]["版"] = self.物[i].get("版", 1) + 1
        self._履歴を足す(i)

    def _版を照らす(self, i: str, 読んだ版: str | None) -> None:
        if 読んだ版 is None:
            return
        今 = self.版を読む(i)
        if 今 != str(読んだ版):
            raise 版が違う(f"読んだ後に書かれている（読んだ版 {読んだ版}・今の版 {今}）＝上書きしない。読み直して組み直す")

    def _シート(self, シートid: str) -> dict[str, list[list[str]]]:
        x = self.物.get(シートid)
        if x is None or x["mimeType"] != シートのmime:
            raise 見つからない("シートが無い")
        return x["タブ"]

    @staticmethod
    def _範囲を割る(範囲: str) -> tuple[str, int, int]:
        """'タブ!A1:Z' → (タブ, 始まりの行 0 起点, 始まりの列 0 起点)。"""
        タブ, _, セル = 範囲.rpartition("!")
        if not タブ:
            タブ, セル = セル, "A1"
        if len(タブ) >= 2 and タブ[0] == タブ[-1] == "'":   # 'タブ' の囲みを外し、中の '' を ' に戻す（Sheets の A1 の書き方）
            タブ = タブ[1:-1].replace("''", "'")
        頭 = セル.split(":")[0]
        字 = "".join(c for c in 頭 if c.isalpha()) or "A"
        数 = "".join(c for c in 頭 if c.isdigit()) or "1"
        列 = 0
        for c in 字.upper():
            列 = 列 * 26 + (ord(c) - 64)
        return タブ, int(数) - 1, 列 - 1

    # Drive口
    def 子を並べる(self, フォルダid: str) -> list[dict]:
        return [{"id": x["id"], "name": x["name"], "mimeType": x["mimeType"], "createdTime": x.get("createdTime", "")}
                for x in self.物.values() if x["親"] == フォルダid]

    def 名で引く(self, 親id: str, 名: str) -> dict | None:
        hits = [x for x in self.子を並べる(親id) if x["name"] == 名]
        if len(hits) > 1:  # 実の口と同じく、同じ名が 2 つ以上なら選ばずに止める
            raise LookupError(f"同じ親の下に同じ名の物が {len(hits)} つ在る（どれかを選ばずに止める・訳に名は出さない＝名が組・会社を持つ）")
        return hits[0] if hits else None

    def 表を読む(self, シートid: str, 範囲: str, *, 式で: bool = False) -> list[list[str]]:
        # 作り物は式を計算しない。試験が明示した「計算結果」だけを値として返す。
        # 式で=True は保存した式を返し、計算結果の有無で正本の式が変わることはない。
        タブ, 行, 列 = self._範囲を割る(範囲)
        表 = self._シート(シートid)
        if タブ not in 表:
            raise 見つからない("タブが無い")
        値 = 表[タブ] if 式で else self._表示(シートid, タブ)
        out = [[_字(c) for c in r[列:]] for r in 値[行:]]
        while out and not any(out[-1]):
            out.pop()
        return 見出しの幅に揃える(out)   # 実の口と同じ形（行の末の空を落として見出しの幅に埋める）

    def _表示(self, シートid: str, タブ: str) -> list[list]:
        """表示の値。A1 が ARRAYFORMULA で A1 の外に字が在れば、実の Sheets と同じく A1 は #REF!・ほかは残った字
        （広がる所がふさがった式は広がらない）。そうでなければ試験が明示した「計算結果」か、保存した字。"""
        g = self._シート(シートid)[タブ]
        if g and g[0] and str(g[0][0]).upper().startswith("=ARRAYFORMULA") and any(
                str(v).strip() for r, row in enumerate(g) for c, v in enumerate(row) if (r, c) != (0, 0)):
            return [["#REF!", *g[0][1:]], *g[1:]]
        return self.物[シートid].get("計算結果", {}).get(タブ, g)

    def 表をまとめて読む(self, シートid: str, 範囲たち: list[str]) -> list[list[list[str]]]:
        self.まとめて読んだ = getattr(self, "まとめて読んだ", 0) + 1
        return [self.表を読む(シートid, r) for r in 範囲たち]

    def _在るタブ(self, シートid: str, タブ: str) -> list[list[str]]:
        """書く先のタブ。本物の Drive は無いタブへの書きを範囲の読めない赤で止める＝作り物も黙って作らず止める
        （作り物がタブを作ると、タブの名を渡さずにシートを作る呼び方が試験で緑・本番だけ赤になる）。"""
        表 = self._シート(シートid)
        if タブ not in 表:
            raise 見つからない(f"タブが無い（在るタブは {len(表)} 枚）")
        return 表[タブ]

    def _決めた格子(self, シートid: str, タブ: str) -> tuple[int, int] | None:
        """格子を持つタブ＝この口が作ったタブ（シートを作る）と 格子を決める・格子を広げる で決めたタブ。"""
        return self.物[シートid].get("格子", {}).get(タブ)

    def _格子(self, シートid: str, タブ: str) -> tuple[int, int]:
        """タブの格子。決めた物が無いタブ（試験が中身を直に置いたタブ＝前から在る物）は、既定と今の中身の大きい方と読む。"""
        表 = self._在るタブ(シートid, タブ)
        決めた = self._決めた格子(シートid, タブ)
        if 決めた:
            return 決めた
        return (max(格子の既定[0], len(表)), max(格子の既定[1], max((len(r) for r in 表), default=0)))

    def 格子を決める(self, シートid: str, タブ: str, 行の数: int, 列の数: int) -> None:
        """試験で組む時の手伝い: タブの格子を決める（中身はそのまま）。"""
        self._在るタブ(シートid, タブ)
        self.物[シートid].setdefault("格子", {})[タブ] = (行の数, 列の数)

    def 格子を読む(self, シートid: str) -> dict[str, tuple[int, int]]:
        return {t: self._格子(シートid, t) for t in self._シート(シートid)}

    def 格子を広げる(self, シートid: str, タブ: str, 行の数: int, 列の数: int) -> None:
        行, 列 = self._格子(シートid, タブ)
        if 行 >= 行の数 and 列 >= 列の数:
            return
        self.物[シートid].setdefault("格子", {})[タブ] = (max(行, 行の数), max(列, 列の数))
        self._変えた(シートid)

    def _格子に収まる(self, シートid: str, タブ: str, 行の数: int, 列の数: int) -> None:
        """格子を持つタブだけ照らす（試験が中身を直に置いたタブは大きさを知らない＝止めない）。"""
        if not self._決めた格子(シートid, タブ):
            return
        行, 列 = self._格子(シートid, タブ)
        if 行の数 > 行 or 列の数 > 列:
            raise 格子の外(f"「{タブ}」の格子（{行} 行 × {列} 列）の外へ書く（要る {行の数} 行 × {列の数} 列）")

    def 表へ書く(self, シートid: str, 範囲: str, 値: list[list], *, 読んだ版: str | None = None) -> None:
        タブ, 行, 列 = self._範囲を割る(範囲)
        表 = self._在るタブ(シートid, タブ)
        self._版を照らす(シートid, 読んだ版)
        # 要る大きさは書く所（_範囲を割る の読み）から出す＝「タブ!A:C」や ! の無い範囲も同じ読みで照らす
        self._格子に収まる(シートid, タブ, 行 + max(len(値), 1), 列 + max((len(r) for r in 値), default=1))
        self._変えた(シートid)
        for k, r in enumerate(値):
            while len(表) <= 行 + k:
                表.append([])
            row = 表[行 + k]
            while len(row) < 列 + len(r):
                row.append("")
            for j, c in enumerate(r):
                row[列 + j] = "" if c is None else str(c)

    def 表へ足す(self, シートid: str, 範囲: str, 値: list[list]) -> None:
        タブ, _, 列 = self._範囲を割る(範囲)
        表 = self._在るタブ(シートid, タブ)
        # 足す（INSERT_ROWS）は行を差し込む＝行は格子を超えてよい。列は格子の内だけ（実の口が列を足すかに頼らない）
        行の数, 列の数 = self._格子(シートid, タブ)
        要る列 = 列 + max((len(r) for r in 値), default=0)
        if self._決めた格子(シートid, タブ) and 要る列 > 列の数:
            raise 格子の外(f"「{タブ}」の格子（{列の数} 列）の外へ足す（要る {要る列} 列）")
        self._変えた(シートid)
        末 = len(表)
        while 末 and all(c in ("", None) for c in 表[末 - 1]):
            末 -= 1
        del 表[末:]
        for r in 値:
            表.append([""] * 列 + ["" if c is None else str(c) for c in r])
        if self.物[シートid].get("格子", {}).get(タブ):
            self.物[シートid]["格子"][タブ] = (max(行の数, len(表)), 列の数)

    def _範囲だけ読む(self, シートid: str, 範囲: str) -> list[list[str]]:
        """実の Sheets と同じく、範囲の終わり（'B1' は 1 つのセル・'B1:C3' は 3 行 2 列・'A1:Z' は Z 列まで）で切って読む
        （表を読む は始まりから末まで返す＝まとめ書きの前の値の照らしだけがこれを使う）。"""
        import re
        セル = 範囲.rpartition("!")[2]
        頭, _, 尾 = セル.partition(":")
        尾 = 尾 if _ else 頭

        def 数(x, 字か):
            m = re.fullmatch(r"([A-Za-z]*)(\d*)", x)
            if not m:
                return None
            if 字か:
                n = 0
                for c in m.group(1).upper():
                    n = n * 26 + (ord(c) - 64)
                return n or None
            return int(m.group(2)) if m.group(2) else None
        行の終わり, 列の終わり = 数(尾, False), 数(尾, True)
        _, 行の始め, 列の始め = self._範囲を割る(範囲)
        out = self.表を読む(シートid, 範囲)
        if 行の終わり is not None:
            out = out[:max(行の終わり - 行の始め, 0)]
        if 列の終わり is not None:
            out = [r[:max(列の終わり - 列の始め, 0)] for r in out]
        while out and not any(out[-1]):
            out.pop()
        return [list(r) for r in out]

    def 表へまとめて書く(self, シートid: str, 書く: list[tuple[str, list[list]]], *,
                   前の値: list[list[list]] | None = None) -> None:
        """実の口と同じ: 頭のセルだけの範囲は値の終わりまで広げ（drive口.終わりまで）、頼みの上限で塊に割り、塊ごとに 前の値を照らす → 書く → 読み直す。
        塊の中は全部当たるか何も当たらない。"""
        書く = [(終わりまで(r, v), [list(x) for x in v]) for r, v in 書く]
        if 前の値 is not None and len(前の値) != len(書く):
            raise ValueError(f"前の値の数（{len(前の値)}）が書く数（{len(書く)}）と違う")
        塊たち = 塊に割る(書く)
        for k, (始め, 終わり) in enumerate(塊たち):
            try:
                self._塊を数える()
                if 前の値 is not None:
                    for (r, _), 前 in zip(書く[始め:終わり], 前の値[始め:終わり]):
                        if not 同じ中身(self._範囲だけ読む(シートid, r), 前):
                            raise 版が違う("読んだ後に書かれている範囲がある＝この塊を書かない。読み直して組み直す")
                控え, 履歴の数 = copy.deepcopy(self.物[シートid]), len(self.版の履歴.get(シートid, []))
                try:
                    for r, v in 書く[始め:終わり]:
                        self.表へ書く(シートid, r, v)
                except Exception:
                    self.物[シートid] = 控え   # 塊の中は全部当たるか何も当たらない
                    del self.版の履歴[シートid][履歴の数:]
                    raise
                for r, v in 書く[始め:終わり]:
                    if not 書いた所が同じか(self.表を読む(シートid, r), v):
                        raise 読み直しが違う("書いた後に読み直すと書いた値と違う")
            except Exception as e:
                if k == 0:
                    raise
                raise 途中まで書いた(k, len(塊たち), 始め) from e

    def タブを並べる(self, シートid: str) -> list[str]:
        return list(self._シート(シートid))

    def ファイルを読む(self, file_id: str) -> bytes:
        x = self.物.get(file_id)
        if x is not None and x["mimeType"] == シートのmime:
            raise シートは読めない()   # 実の口と同じ（書き出しは 1 枚目のタブしか出ない＝読まずに止める）
        if x is not None and x["mimeType"].startswith("application/vnd.google-apps."):
            raise Googleの物は読めない(x["mimeType"])   # 実の口と同じ（ドキュメントも書き出さない）
        if x is None or "中身" not in x:
            raise 見つからない("file が無い")
        return x["中身"]

    def ファイルを複製する(self, file_id: str, 親id: str, 名: str) -> str:
        """実の files.copy と同じく丸ごと写す（シートは全部のタブ・格子・中身・mime。印と版は写さない＝新しい file）。"""
        x = self.物.get(file_id)
        if x is None or x["mimeType"] == フォルダのmime:
            raise 見つからない("file が無い")
        写す = {k: copy.deepcopy(v) for k, v in x.items() if k not in ("id", "name", "親", "版", "印")}
        return self._作る(親id, 名, 写す.pop("mimeType"), **写す)

    def ファイルを置く(self, 親id: str, 名: str, 中身: bytes, mime: str) -> str:
        return self._作る(親id, 名, mime, 中身=bytes(中身))

    def ファイルを書き換える(self, file_id: str, 中身: bytes, *, 読んだ版: str | None = None) -> None:
        """実の口と同じ: 在る file の中身だけを置き換える（作らない・名・親・mime は触らない）。無い file は 見つからない・
        中身を持たない物（フォルダ・シート）は ValueError。読んだ版 が今の版と違えば 版が違う で書かない。"""
        x = self.物.get(file_id)
        if x is None:
            raise 見つからない("file が無い")
        if "中身" not in x:
            raise ValueError(f"中身を書き換えられない種類の file（{x.get('mimeType')}）")
        self._版を照らす(file_id, 読んだ版)
        x["中身"] = bytes(中身)
        self._変えた(file_id)

    def シートを作る(self, 親id: str, 名: str, タブたち: list[str] | None = None) -> str:
        """実の口と同じく、file を作ってから 作ったシートにタブを持たせる（2 つの打ちの間で落ちれば初めの 1 枚のシートが残る）。"""
        i = self._作る(親id, 名, シートのmime, タブ={"シート1": []}, 格子={"シート1": 格子の既定})
        if タブたち:
            self.作ったシートにタブを持たせる(i, list(タブたち))
        return i

    def 作ったシートにタブを持たせる(self, シートid: str, タブたち: list[str]) -> None:
        タブ = self._シート(シートid)
        x = self.物[シートid]
        足りない = [t for t in タブたち if t not in タブ]
        if not 足りない:
            return
        格子 = x.setdefault("格子", {})
        if len(タブ) == 1 and not any(t in タブ for t in タブたち):
            (頭,) = タブ   # 実の口と同じく、在るタブがどれも並びに無い 1 枚だけなら最初の名へ改名する
            タブ[足りない[0]] = タブ.pop(頭)
            格子[足りない[0]] = 格子.pop(頭, 格子の既定)
            足りない = 足りない[1:]
        for t in 足りない:   # 実の addSheet と同じく後ろへ足す（1 回の batchUpdate は全部当たるか何も当たらない）
            タブ[t] = []
            格子[t] = 格子の既定
        self._変えた(シートid)

    def タブを足す(self, シートid: str, タブたち: list[str]) -> None:
        """在るシートへ足りないタブだけを後ろへ足す（実の addSheet と同じ・改名しない・在るタブは触らない）。"""
        タブ = self._シート(シートid)
        足りない = [t for t in dict.fromkeys(タブたち) if t not in タブ]
        if not 足りない:
            return
        格子 = self.物[シートid].setdefault("格子", {})
        for t in 足りない:
            タブ[t] = []
            格子[t] = 格子の既定
        self._変えた(シートid)

    def タブの名を変える(self, シートid: str, 名の対: list[tuple[str, str]]) -> None:
        """実の口と同じ: 全部当たるか何も当たらない・前の名が無ければ 見つからない・新しい名が在れば ValueError。並びは保つ。"""
        対 = [(str(a), str(b)) for a, b in 名の対 if a != b]
        if not 対:
            return
        タブ = self._シート(シートid)
        前たち = {a for a, _ in 対}
        if any(a not in タブ for a, _ in 対):
            raise 見つからない("変える前の名のタブが無い")
        if any(b in タブ and b not in 前たち for _, b in 対) or len({b for _, b in 対}) != len(対):
            raise ValueError("新しい名のタブが既に在る・同じ新しい名が 2 つ＝変えない")
        変え = dict(対)
        x = self.物[シートid]
        x["タブ"] = {変え.get(t, t): v for t, v in タブ.items()}
        for 欄 in ("格子", "計算結果"):
            if 欄 in x:
                x[欄] = {変え.get(t, t): v for t, v in x[欄].items()}
        self._変えた(シートid)

    def タブの並びを変える(self, シートid: str, 並び: list[str]) -> None:
        タブ = self._シート(シートid)
        並び = list(dict.fromkeys(並び))
        if any(t not in タブ for t in 並び):
            raise 見つからない("並べるタブが無い")
        if list(タブ)[:len(並び)] == 並び:
            return
        self.物[シートid]["タブ"] = {t: タブ[t] for t in 並び} | {t: v for t, v in タブ.items() if t not in 並び}
        self._変えた(シートid)

    def タブを写す(self, シートid: str, 元のタブ: str, 新しい名: str) -> None:
        """実の口と同じ: 値・格子・形・計算結果ごと元のすぐ後ろへ写す（元は変えない）・元が無ければ 見つからない・新しい名が在れば ValueError。"""
        タブ = self._シート(シートid)
        if 元のタブ not in タブ:
            raise 見つからない("写す元のタブが無い")
        if 新しい名 in タブ:
            raise ValueError("新しい名のタブが既に在る＝写さない")
        x = self.物[シートid]

        def 後ろへ(d: dict) -> dict:
            out = {}
            for t, v in d.items():
                out[t] = v
                if t == 元のタブ:
                    out[新しい名] = copy.deepcopy(v)
            return out
        x["タブ"] = 後ろへ(タブ)
        for 欄 in ("格子", "計算結果", "形"):
            if 元のタブ in x.get(欄, {}):
                x[欄] = 後ろへ(x[欄])
        self._変えた(シートid)

    def タブを消す(self, シートid: str, タブ: str, 読んだ中身: list[list]) -> None:
        """既定の口は消さない（消せない で止まる）。消すのは drive口.消しを開く で名指しの命令が開けた口だけ。"""
        消さない("タブを消す")

    def _タブを消す(self, シートid: str, タブ: str, 読んだ中身: list[list]) -> None:
        """実の口と同じ: 今の中身が読んだ中身と違えば 版が違う で消さない。"""
        表 = self._シート(シートid)
        if タブ not in 表:
            raise 見つからない("タブが無い")
        if not 同じ中身(self.表を読む(シートid, f"{タブ}!A1:ZZ"), 読んだ中身):
            raise 版が違う("タブの中身が読んだ時と違う＝消さない。読み直して控えを取り直す")
        del 表[タブ]
        for 欄 in ("格子", "計算結果"):
            self.物[シートid].get(欄, {}).pop(タブ, None)
        self._変えた(シートid)

    def 式を書く(self, シートid: str, タブ: str, 式: str, *, 読んだ版: str | None = None) -> None:
        """実の口と同じ: タブを空けて A1 へ式の字を 1 つだけ置く（作り物は計算しない＝字のまま）。"""
        if not isinstance(式, str) or not 式.startswith("="):
            raise ValueError("式は = で始まる字")
        self._版を照らす(シートid, 読んだ版)
        self._在るタブ(シートid, タブ)
        self._シート(シートid)[タブ] = [[式]]
        self._変えた(シートid)

    def セルを読む(self, シートid: str, タブ: str) -> list[list[dict]]:
        """保存した値を型のまま（数は数・真偽は真偽・= で始まる字は式）と、表示の形（self.物[id]["形"][タブ][(行, 列)]）つきで。"""
        g = self._在るタブ(シートid, タブ)
        形 = self.物[シートid].get("形", {}).get(タブ, {})
        行の数 = max([len(g), *(r + 1 for r, _ in 形)])
        out = []
        for r in range(行の数):
            row = g[r] if r < len(g) else []
            幅 = max([len(row), *(c + 1 for rr, c in 形 if rr == r)])
            out.append([{"種": _種(v), "値": "" if v is None else v, "形": 形.get((r, c))}
                        for c, v in ((c, row[c] if c < len(row) else "") for c in range(幅))])
        return out

    def セルを書く(self, シートid: str, タブ: str, 行: int, 列: int, 値: list[list[dict]], *,
                 読んだ版: str | None = None) -> None:
        """実の口と同じ: 型と表示の形のまま書く（空は値も形も外す・誤りは書けず止める＝何も変えずに）。"""
        if 行 < 0 or 列 < 0:
            raise ValueError("行と列は 0 起点の正の数")
        for r in 値:
            for c in r:
                if c.get("種", "") not in ("", "字", "数", "真偽", "式"):
                    raise ValueError("誤りのセルは書けない（元の式から直す）" if c.get("種") == "誤り" else "知らない種のセル")
        表 = self._在るタブ(シートid, タブ)
        self._版を照らす(シートid, 読んだ版)
        self._格子に収まる(シートid, タブ, 行 + max(len(値), 1), 列 + max((len(r) for r in 値), default=1))
        self._変えた(シートid)
        形 = self.物[シートid].setdefault("形", {}).setdefault(タブ, {})
        for k, r in enumerate(値):
            while len(表) <= 行 + k:
                表.append([])
            row = 表[行 + k]
            while len(row) < 列 + len(r):
                row.append("")
            for j, c in enumerate(r):
                row[列 + j] = c["値"] if c.get("種") else ""
                if c.get("形"):
                    形[(行 + k, 列 + j)] = copy.deepcopy(c["形"])
                else:
                    形.pop((行 + k, 列 + j), None)

    def タブを守る(self, シートid: str, タブ: str, 説明: str) -> None:
        self._在るタブ(シートid, タブ)
        守り = self.物[シートid].setdefault("守り", {})
        if タブ not in 守り:
            守り[タブ] = 説明
            self._変えた(シートid)

    def 名を変える(self, file_id: str, 新しい名: str) -> None:
        if file_id not in self.物:
            raise 見つからない("file が無い")
        if not isinstance(新しい名, str) or not 新しい名.strip():
            raise ValueError("新しい名が空")
        self.物[file_id]["name"] = 新しい名
        self._変えた(file_id)

    def 移す(self, file_id: str, 新しい親id: str) -> None:
        if file_id not in self.物 or 新しい親id not in self.物:
            raise 見つからない("file か移す先が無い")
        self.物[file_id]["親"] = 新しい親id
        self._変えた(file_id)

    def 印を書く(self, file_id: str, 鍵: str, 値: str) -> None:
        if file_id not in self.物:
            raise 見つからない("file が無い")
        if not isinstance(鍵, str) or not 鍵.strip() or not isinstance(値, str):
            raise ValueError("印の鍵・値は字（鍵は空でない）")
        外れ = 印の外れ(鍵, 値)
        if 外れ:   # 実の Drive と同じ所で拒む（素通しにすると日本語の鍵でも試験が緑になり、本番で初めて 403 で落ちる）
            raise 印が拒まれる(外れ)
        self.物[file_id].setdefault("印", {})[鍵] = 値
        self._変えた(file_id)

    def 印を読む(self, file_id: str) -> dict[str, str]:
        if file_id not in self.物:
            raise 見つからない("file が無い")
        return dict(self.物[file_id].get("印") or {})

    def リンク(self, file_id: str) -> str:
        if file_id not in self.物:
            raise 見つからない("file が無い")
        return f"https://作り物.invalid/{file_id}"

    def フォルダを作る(self, 親id: str, 名: str) -> str:
        return self._作る(親id, 名, フォルダのmime)

    def 親を読む(self, file_id: str) -> dict:
        if file_id not in self.物:
            raise 見つからない("file が無い")
        頭 = file_id
        while self.物[頭]["親"] is not None:
            頭 = self.物[頭]["親"]
        return {"親": self.物[file_id]["親"], "ドライブ": 頭 if self.物[頭].get("共有ドライブ") else None}

    def 版の履歴を読む(self, file_id: str) -> list[dict]:
        if file_id not in self.物:
            raise 見つからない("file が無い")
        if self.物[file_id]["mimeType"] == フォルダのmime:   # 実の Drive もフォルダの revisions は拒む
            raise ValueError("フォルダは版の履歴を持たない")
        return [dict(x) for x in self.版の履歴.get(file_id, [])]

    def 版を読む(self, file_id: str) -> str:
        if file_id not in self.物:
            raise 見つからない("file が無い")
        return str(self.物[file_id].get("版", 1))

    def 字を読む(self, file_id: str) -> str:
        return 字にする(self.ファイルを読む(file_id))

    def 行を消す(self, シートid: str, タブ: str, 行番号: int, 読んだ行: list) -> None:
        """既定の口は消さない（消せない で止まる）。消すのは drive口.消しを開く で名指しの命令が開けた口だけ。"""
        消さない("行を消す")

    def _行を消す(self, シートid: str, タブ: str, 行番号: int, 読んだ行: list) -> None:
        """実の口と同じ: 今の行が読んだ行と違えば 版が違う で消さない。消した行より下は 1 つ上へ詰まる。"""
        if not isinstance(行番号, int) or 行番号 < 1:
            raise ValueError(f"行番号は 1 起点の数（{行番号!r}）")
        表 = self._在るタブ(シートid, タブ)
        今 = 表[行番号 - 1] if 行番号 <= len(表) else []
        if not 同じ行(今, 読んだ行):
            raise 版が違う(f"タブの {行番号} 行目が読んだ時と違う＝消さない。読み直して組み直す")
        if 行番号 <= len(表):
            del 表[行番号 - 1]
        self._変えた(シートid)

    def 列を消す(self, シートid: str, タブ: str, 列番号: int, 読んだ列: list) -> None:
        """既定の口は消さない（消せない で止まる）。消すのは drive口.消しを開く で「列を消す」が開けた口だけ。"""
        消さない("列を消す")

    def _列を消す(self, シートid: str, タブ: str, 列番号: int, 読んだ列: list) -> None:
        """実の口と同じ: 今の列が読んだ列と違えば 版が違う で消さない。消した列より右は 1 つ左へ詰まり、格子は 1 列狭まる。"""
        from drive口 import 列の値
        if not isinstance(列番号, int) or isinstance(列番号, bool) or 列番号 < 1:
            raise ValueError(f"列番号は 1 起点の数（{列番号!r}）")
        表 = self._在るタブ(シートid, タブ)
        if 列の値(表, 列番号 - 1) != 列の値([[c] for c in 読んだ列], 0):
            raise 版が違う(f"タブの {列番号} 列目が読んだ時と違う＝消さない。読み直して組み直す")
        for r in 表:
            if len(r) >= 列番号:
                del r[列番号 - 1]
        格子 = self.物[シートid].get("格子", {})
        if 格子.get(タブ):
            行, 列 = 格子[タブ]
            格子[タブ] = (行, max(列 - 1, 0))
        self._変えた(シートid)

    def 行をまとめて消す(self, シートid: str, タブ: str, 行たち: list[tuple[int, list]]) -> None:
        """既定の口は消さない（消せない で止まる）。開けるのは 行を消す の開け。"""
        消さない("行を消す")

    def _行をまとめて消す(self, シートid: str, タブ: str, 行たち: list[tuple[int, list]]) -> None:
        """実の口と同じ: 全部の行を照らしてから（1 行でも違えば 版が違う で何も消さない）、後ろの行から 1 回で消す。"""
        行たち = 行たちを照らす(行たち)
        if not 行たち:
            return
        表 = self._在るタブ(シートid, タブ)
        for n, 読んだ in 行たち:
            if not 同じ行(表[n - 1] if n <= len(表) else [], 読んだ):
                raise 版が違う(f"タブの {n} 行目が読んだ時と違う＝どの行も消さない。読み直して組み直す")
        for n, _ in sorted(行たち, reverse=True):
            if n <= len(表):
                del 表[n - 1]
        self._変えた(シートid)
