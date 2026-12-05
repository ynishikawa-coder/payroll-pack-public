"""1 人 1 ファイルの HTML の表の勤怠（勤怠ツールが表計算の拡張子で書き出す、中身は HTML の表の月の勤怠）の読み口。

製品の名と既定の並びを持たない（⟦鍵:給与計算/パックに製品ごとの物を置かない⟧）。殻が渡す物:
- ファイルたち: [(file の名, 中身の bytes か字)]。1 人 1 ファイル。中身の頭が本当の表計算の file（D0CF11E0・PK）なら止める
  （`Excel出勤簿` で読む物）。字のコードは UTF-8、読めなければ cp932。
- 文脈.対応表: マスタ 9_勤怠ツール・給与ソフトとの字の対応 の行（初期設定/対応表.読む だけが読む）。1 社は勤怠ツールを 1 つ使う＝道具 は行を選ばない。
- 並び: 名 → 字。渡さなければ 9_勤怠ツール・給与ソフトとの字の対応 の 種＝列 の行（`列.<パックの名>`）と 種＝並び の行（`並び.<パックの名>`）の
  勤怠ツールでの字から引く。要る物が無ければ止まる（既定の並びで黙って読まない）。
  - `列.<役>`: 列の字（`Z`・`N-P,T-V`＝範囲を足す）か、見出しの字（`出勤|出勤時刻`＝どれかと同じ見出しの欄）。
    役は 日付・出・退・区分・休暇・休憩・実働・深夜・備考（日付・出・退・実働 は必ず）。
  - `並び.見出しの行`（`20-23`＝この行の中で見出しを探す）・`並び.日の始めの行`（`24`）・`並び.時間の書き方`（`60進`＝`8.30` は
    8 時間 30 分／`10進`＝`8.50` は 8.5 時間。事務所の勤怠ツールの書き出しの形）は必ず。書き方を取り違えると日の和も合計のセルも
    同じに読み違えて照らしでも見つからないので、既定を持たず、無いか外の字なら止める。
  - `並び.合計`（`O14`＝月の労働の合計のセル。日の実働の和と照らす）・`並び.実働の見出し`（実働の列の見出しに含む語。
    無ければ止める＝並びの違う file を黙って読まない）・`並び.番号の見出し`・`並び.氏名の見出し`（頭の行で人を探す見出し）・
    `並び.file名`（頭に無い時に file の名から人を読む正規表現。名の組 番号・氏名）・`並び.読まない行`（日付の読めない行で、どれかの欄の字が
    丸ごとこの語のどれか〔`合計|小計`〕なら読まない＝事務所の勤怠ツールの合計の行。合計の字が日付の欄に無い会社も同じ。ただし
    出・退・区分・休暇に字のある行は読まずに捨てず要確認、実働・休憩・深夜に字のある行は `並び.合計` を渡した時だけ読まない）は任意。
日の始めの行より下で日付の欄が日付に読めない行は、黙って捨てずに行の字を引いてその人の全部の日を要確認にする（その日の勤務が
消えたまま確定させない＝仮が残る人は出さない）。読まないのは 全部が空の行・期間の外の日付の行・`並び.読まない行` の行だけ。
行の番号は file の中の表の行を上から 1 で数えた物（表計算で開いた時の行）。時間（実働・休憩・深夜・合計）は h:mm か、数だけの字を
`並び.時間の書き方` で読む。
時刻の欄は最初の時刻を出・最後の時刻を退にする（打刻の印の字は読まない）。`翌` と出より前の退は +24 時間。
人: 9_勤怠ツール・給与ソフトとの字の対応 の 種＝人 の行（勤怠ツールでの字＝番号）で番号 → 社員ID。無ければ氏名を 文脈.社員 で引く（空白を除いて 1 人に当たる時）。
どちらも無ければ `仮:<番号か氏名>`。同じ人の 2 つの file は止める。日の実働の和が 合計 と合わない人は全部の日を要確認。
"""
import html.parser
import re
import unicodedata

from . import 口
from 初期設定 import 対応表 as 対応表の口

種別 = "勤怠システムの月報"  # 勤怠の形.md の 原本の種別 の語（ツールの名は表 A に出さない）
役たち = ("日付", "出", "退", "区分", "休暇", "休憩", "実働", "深夜", "備考")
要る役 = ("日付", "出", "退", "実働")
並びの名たち = ("見出しの行", "日の始めの行", "時間の書き方", "合計", "実働の見出し", "番号の見出し", "氏名の見出し", "file名", "読まない行")
要る並び = ("見出しの行", "日の始めの行", "時間の書き方")
時間の書き方たち = ("60進", "10進")  # 口.長さの分 の書き方（日次の勤怠CSV と同じ 2 つ）
列の印, 並びの印 = "列.", "並び."
空の字 = ("", "-", "--", "―", "－", "ー")
_時刻 = re.compile(r"翌?\s*\d{1,2}[:：]\d{2}")
_列の字 = re.compile(r"[A-Z]{1,3}(?:-[A-Z]{1,3})?(?:,[A-Z]{1,3}(?:-[A-Z]{1,3})?)*")


def 対応表の並び(表: dict) -> dict:
    """読んだ 9_勤怠ツール・給与ソフトとの字の対応（初期設定/対応表.読む）の 列・並び の行 → {印つきの名: 字}。"""
    return {**{列の印 + k: v for k, v in 表["列"].items()}, **{並びの印 + k: v for k, v in 表["並び"].items()}}


def _列の番号(字: str) -> int:
    n = 0
    for c in 字:
        n = n * 26 + ord(c) - 64
    return n - 1


def _列たち(字: str) -> list[int]:
    out = []
    for 部 in 字.split(","):
        a, _, b = 部.partition("-")
        out += list(range(_列の番号(a), _列の番号(b or a) + 1))
    return out


def _セルの番地(字: str) -> tuple[int, int]:
    m = re.fullmatch(r"([A-Z]{1,3})(\d+)", 字)
    if not m:
        raise ValueError(f"HTMLの表の勤怠: 並び.合計「{字}」はセルの番地（例 `O14`）でない")
    return int(m.group(2)), _列の番号(m.group(1))


def _行の範囲(字: str, 名: str) -> range:
    m = re.fullmatch(r"(\d+)(?:-(\d+))?", 字)
    if not m:
        raise ValueError(f"HTMLの表の勤怠: 並び.{名}「{字}」は行の番号（例 `20-23`）でない")
    return range(int(m.group(1)), int(m.group(2) or m.group(1)) + 1)


def _正規(s) -> str:
    return "".join(unicodedata.normalize("NFKC", str(s or "")).split())


class _表をほどく(html.parser.HTMLParser):
    """HTML の表の行 → セルの字の行（colspan・rowspan を列に広げる）。file の中の表を上から順に 1 つの行の列にする。"""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.行たち: list[list[str]] = []
        self._行 = None
        self._セル = None
        self._広げ = 1
        self._縦 = {}   # 列 → (残りの行の数, 字)

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "tr":
            self._行 = []
        elif tag in ("td", "th") and self._行 is not None:
            self._セル, self._広げ = [], max(1, int(a.get("colspan") or 1))
            self._縦の数 = max(1, int(a.get("rowspan") or 1))
        elif tag == "br" and self._セル is not None:
            self._セル.append(" ")

    def handle_data(self, data):
        if self._セル is not None:
            self._セル.append(data)

    def _縦を埋める(self):
        while len(self._行) in self._縦:
            n, 字 = self._縦[len(self._行)]
            self._行.append(字)
            if n <= 1:
                del self._縦[len(self._行) - 1]
            else:
                self._縦[len(self._行) - 1] = (n - 1, 字)

    def handle_endtag(self, tag):
        if tag in ("td", "th") and self._セル is not None:
            self._縦を埋める()
            字 = " ".join("".join(self._セル).split())
            for _ in range(self._広げ):
                if self._縦の数 > 1:
                    self._縦[len(self._行)] = (self._縦の数 - 1, 字)
                self._行.append(字)
            self._セル = None
        elif tag == "tr" and self._行 is not None:
            self._縦を埋める()
            self.行たち.append(self._行)
            self._行 = None


def 表にする(中身: bytes | str, file名: str) -> list[list[str]]:
    if isinstance(中身, bytes):
        if 中身[:4] == b"\xd0\xcf\x11\xe0" or 中身[:2] == b"PK":
            raise ValueError(f"{file名}: 中身が本当の表計算の file（HTML の表でない）。Excel出勤簿 で読む")
        for コード in ("utf-8", "cp932"):
            try:
                中身 = 中身.decode(コード)
                break
            except UnicodeDecodeError:
                continue
        else:
            raise ValueError(f"{file名}: 字のコードが UTF-8 でも cp932 でもない")
    p = _表をほどく()
    p.feed(中身.lstrip("﻿"))
    p.close()
    if not p.行たち:
        raise ValueError(f"{file名}: HTML の表が無い")
    return p.行たち


def _並びを決める(並び: dict) -> tuple[dict, dict]:
    列, 他 = {}, {}
    for k, v in 並び.items():
        if not v:
            continue
        if k.startswith(列の印):
            列[k[len(列の印):]] = v
        elif k.startswith(並びの印):
            他[k[len(並びの印):]] = v
        else:
            raise ValueError(f"HTMLの表の勤怠: 並びの名「{k}」は {列の印}<役> か {並びの印}<名> でない")
    知らない = [k for k in 列 if k not in 役たち] + [k for k in 他 if k not in 並びの名たち]
    if 知らない:
        raise ValueError(f"HTMLの表の勤怠: 並びの名「{'・'.join(知らない)}」は 役 {'・'.join(役たち)}／並び {'・'.join(並びの名たち)} の外")
    足りない = [列の印 + r for r in 要る役 if r not in 列] + [並びの印 + r for r in 要る並び if r not in 他]
    if 足りない:
        raise ValueError(f"HTMLの表の勤怠: 並びに {'・'.join(足りない)} が無い（マスタ 9_勤怠ツール・給与ソフトとの字の対応 の 種＝列／並び の行"
                         f"〔パックの名＝<役>／<名>〕か 並び で殻が渡す。既定の並びは持たない）")
    if 他["時間の書き方"] not in 時間の書き方たち:
        raise ValueError(f"HTMLの表の勤怠: 並び.時間の書き方「{他['時間の書き方']}」は {'・'.join(時間の書き方たち)} の外"
                         "（事務所の勤怠ツールの書き出しの形を殻が渡す。既定は持たない）")
    return 列, 他


def _セル(表, 行: int, 列: int) -> str:
    r = 表[行 - 1] if 0 < 行 <= len(表) else []
    return r[列] if 列 < len(r) else ""


def _列を引く(表, 列: dict, 他: dict, file名: str) -> dict:
    """役 → 列の番号たち。見出しの字の役は 見出しの行 の中で探す。どれか無ければ止める。"""
    範囲 = _行の範囲(他["見出しの行"], "見出しの行")
    out, 無い = {}, []
    for 役, 字 in 列.items():
        if _列の字.fullmatch(字):
            out[役] = _列たち(字)
            continue
        語たち = {_正規(w) for w in 字.split("|") if w.strip()}
        当たり = sorted({j for i in 範囲 for j, c in enumerate(表[i - 1] if i <= len(表) else []) if _正規(c) in 語たち})
        if not 当たり:
            無い.append(f"{役}（{字}）")
        else:
            out[役] = 当たり[:1]
    if 無い:
        raise ValueError(f"{file名}: 見出しの行 {他['見出しの行']} に {'・'.join(無い)} の見出しが無い（このファイルは読まない）")
    if 他.get("実働の見出し"):
        見出し = "".join(_正規(_セル(表, i, j)) for i in 範囲 for j in out["実働"])
        if _正規(他["実働の見出し"]) not in 見出し:
            raise ValueError(f"{file名}: 実働の列の見出しに「{他['実働の見出し']}」が無い（並びの違う file。このファイルは読まない）")
    return out


def _頭で引く(表, 語たち: str, 終わり: int) -> str:
    語 = {_正規(w) for w in 語たち.split("|") if w.strip()}
    for r in 表[:終わり]:
        for j, c in enumerate(r):
            if _正規(c) in 語:
                次 = next((x for x in r[j + 1:] if x.strip()), "")
                if 次:
                    return 次.strip()
    return ""


def _人(表, 他: dict, file名: str) -> tuple[str, str]:
    頭 = _行の範囲(他["見出しの行"], "見出しの行").start - 1
    番号 = _頭で引く(表, 他["番号の見出し"], 頭) if 他.get("番号の見出し") else ""
    氏名 = _頭で引く(表, 他["氏名の見出し"], 頭) if 他.get("氏名の見出し") else ""
    if (not 番号 or not 氏名) and 他.get("file名"):
        m = re.fullmatch(他["file名"], file名)
        if m:
            g = m.groupdict()
            番号 = 番号 or str(g.get("番号") or "").strip()
            氏名 = 氏名 or str(g.get("氏名") or "").strip()
    if not 番号 and not 氏名:
        raise ValueError(f"{file名}: 人（番号・氏名）が頭の行にも file の名にも無い（並び.番号の見出し・氏名の見出し・file名 を渡す）")
    return 番号, 氏名


def _時間(字: str, 書き方: str) -> tuple[int | None, bool]:
    """h:mm か 書き方（60進／10進）の数の長さ → (分, 読めたか)。空の字は (None, True)。"""
    s = str(字 or "").strip()
    if s in 空の字:
        return None, True
    v = 口.長さの分(s, 書き方)
    return v, v is not None


def _合計の行に読める(g, 他: dict) -> bool:
    """読まない語のある行を合計・小計の行と決めてよいか。出・退・区分・休暇に字のある行は日の勤務なので読む側へ残す（要確認）。
    時間（実働・休憩・深夜）の字のある行は、`並び.合計` で月の合計と照らせる時だけ合計の行と見る（捨てた行が日の勤務なら和が合わず止まる）。"""
    if any(g(役) not in 空の字 for 役 in ("出", "退", "区分", "休暇")):
        return False
    return bool(他.get("合計")) or all(g(役) in 空の字 for 役 in ("実働", "休憩", "深夜"))


def _ファイルを読む(file名, 中身, 文脈, 道具, 列, 他, 番号から, 社員) -> tuple[str, str, list]:
    表 = 表にする(中身, file名)
    列番 = _列を引く(表, 列, 他, file名)
    番号, 氏名 = _人(表, 他, file名)
    no = 番号から.get(番号, "") if 番号 else ""
    if not no and 氏名:
        当たり = {v for k, v in 社員.items() if _正規(k) == _正規(氏名)}
        no = str(next(iter(当たり))) if len(当たり) == 1 else ""
    no = no or f"仮:{番号 or 氏名}"
    材料たち, 和, 読めない和, 結べない = [], 0, False, []
    読まない語 = {_正規(w) for w in 他.get("読まない行", "").split("|") if w.strip()}
    始め = int(他["日の始めの行"])
    for i in range(始め, len(表) + 1):
        def g(役, i=i):
            return " ".join(_セル(表, i, j).strip() for j in 列番.get(役, ()) if _セル(表, i, j).strip())
        日字 = re.split(r"[\s(（]", g("日付").strip(), maxsplit=1)[0] if g("日付").strip() else ""
        d = 口.日付を決める(日字, 文脈) if 日字 else None
        if d is None:
            字 = 口.行の字(表[i - 1])
            読まない = any(_正規(str(c)) in 読まない語 for c in 表[i - 1]) and _合計の行に読める(g, 他)
            if 字 and not (日字 and 口.日付の形か(日字)) and not 読まない:
                結べない.append(f"{口.結べない字の理由(字)}（{i}行目）")   # 空の行・期間の外・合計の行のほかは黙って捨てない
            continue
        m = 口.日の材料(氏名, d, file名, NO=no, 原本の場所=f"{i}行目")
        for 役 in ("区分", "休暇"):
            if g(役) and g(役) not in 空の字:
                m.区分を足す(g(役), 文脈)
        出たち, 退たち = _時刻.findall(g("出")), _時刻.findall(g("退"))
        for 役, 当たり in (("出", 出たち), ("退", 退たち)):
            if not 当たり and g(役) not in 空の字:
                m.理由.append(f"{役}「{g(役)}」に時刻が無い")
        出 = 出たち[0].replace(" ", "") if 出たち else ""
        退 = 退たち[-1].replace(" ", "") if 退たち else ""
        m.労働(出, 退, "打刻")
        for 役 in ("実働", "休憩"):
            v, 読めた = _時間(g(役), 他["時間の書き方"])
            if not 読めた:
                m.理由.append(f"{役}「{g(役)}」が読めない")
                if 役 == "実働":
                    読めない和 = True
            elif v is not None and 役 == "実働":
                m.原本の時間["総労働"] = v
                和 += v
            elif v is not None:
                m.事実["時刻の無い休憩"] = str(v)
        if "深夜" in 列番:
            分たち = [_時間(_セル(表, i, j), 他["時間の書き方"]) for j in 列番["深夜"]]
            if not all(ok for _, ok in 分たち):
                m.理由.append(f"深夜「{g('深夜')}」が読めない")
            elif any(v for v, _ in 分たち):
                m.原本の時間["深夜"] = sum(v or 0 for v, _ in 分たち)
        if g("備考"):
            m.備考.append(g("備考"))
        材料たち.append(m)
    if not 材料たち:
        材料たち.append(口.日の材料(氏名, 文脈.日付たち()[0], file名, NO=no, 行がある=False))
        材料たち[0].理由.append(f"{始め}行目から日付の読める行が無い")
    for m in 材料たち:
        m.理由 += 結べない
    if 他.get("合計"):
        r, c = _セルの番地(他["合計"])
        合計, ok = _時間(_セル(表, r, c), 他["時間の書き方"])
        if not ok or 合計 is None:
            照らし = f"労働の合計（{他['合計']}「{_セル(表, r, c)}」）が読めない"
        elif 読めない和 or 和 != 合計:
            照らし = f"日の実働の和 {口.時刻(和)} と労働の合計（{他['合計']}）{口.時刻(合計)} が合わない"
        else:
            照らし = ""
        if 照らし:
            for m in 材料たち:
                m.理由.append(照らし)
    return no, 氏名, 材料たち


def 読む(ファイルたち: list, 文脈, 道具: str = "", 並び: dict | None = None) -> 口.結果:
    道具 = str(道具 or "").strip() or "勤怠ツール"   # 呼び名は字の中だけ（行は選ばない）
    表 = 対応表の口.読む(getattr(文脈, "対応表", None) or ())
    列, 他 = _並びを決める(並び if 並び is not None else 対応表の並び(表))
    番号から = 対応表の口.番号から社員ID(表)
    材料たち, 見た = [], {}
    for file名, 中身 in ファイルたち:
        no, 氏名, ms = _ファイルを読む(file名, 中身, 文脈, 道具, 列, 他, 番号から, 文脈.社員 or {})
        if no in 見た:
            raise ValueError(f"HTMLの表の勤怠: {氏名}（{no}）が 2 つの file にある（{見た[no]}・{file名}）。どちらかを外して渡す")
        見た[no] = file名
        材料たち += ms
    if not 材料たち:
        raise ValueError("HTMLの表の勤怠: file が 1 つも無い")
    return 口.仕上げる(材料たち, 文脈, 種別)
