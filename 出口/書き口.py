"""給与ソフトごとの書き口と支給控除一覧（Drive の型.md §6・§7）。

- 受けるのは `関所を通った` だけ（止めた人たちは来ない・印も書かない）。
- 取り込み: 給与ソフトの形 × 欄の対応（渡す欄）で 1 人 1 行の表を作る。支給月が `-賞与` なら賞与の取り込み。
- 芯の行のうち残高（`出さない項目`＝社保の立て替えの残り）は取り込みにも支給控除一覧にも載せない（月次が台帳へ回す）。
- 支給控除一覧: 雇用（縦）・業務委託（縦）を 1 本ずつ。業務委託の縦の表はここの 1 本だけ。
  事務所の給与ソフトが委託分も取り込む時（形.委託も取り込む）だけ、同じ行から取り込みにも委託の人を載せる（手で写す 2 本目は無い）。
- 名は出口が付ける（名と版.py）。中身は表（行の並び）で返す。取り込みは給与ソフトの形の 渡し方 で、CSV なら bytes にでき、
  表なら 表（行の並び）と名（版・履歴へ移す名）だけを返す（支給控除一覧はいつも表）。この部品は Drive を開かず手順も組まない＝
  手順を組むのは 出口/出す.py・Drive へ書くのは 月次/書く手順を当てる.当てる 1 つ。
"""
from __future__ import annotations

import csv
import io
from dataclasses import dataclass, field
from decimal import Decimal

from .名と版 import 出す名, 名を付ける
from .形 import 給与ソフトの形, 字にする, 欄の組たち, 形を組む, 時間の書き方を読む, 改行たち, 取り込みのクォートたち
from .行 import 行, 賞与か, 支給月を確かめる
from .関所 import 関所を通った, 通ったかを確かめる
from 芯.字 import 同じ会社か as _同社  # 会社の照らしの正本


@dataclass(frozen=True)
class 出す物:
    物: str
    名: 出す名
    表: tuple[tuple[str, ...], ...]
    文字コード: str | None = None
    区切り: str = ","
    空の欄: tuple[str, ...] = ()          # 「NO 欄」の値が芯に無かった所（推して埋めない・空で書いた）
    載せなかった項目: tuple[str, ...] = ()  # 芯の行にあるが対応に渡す欄が無い項目
    渡さなかった人: tuple[str, ...] = ()    # 取り込みに載せなかった人（委託・給与ソフトへ入れない人）＝呼び手へそのまま返す
    渡さなかった訳: tuple[tuple[str, str], ...] = ()  # (NO, 訳)＝渡さなかった人 ごとの外した訳（出す.py が知らせに出す・止めない）
    渡し方: str = "表"                     # 表＝スプレッドシートに書く（出す.py が手順を組む）・CSV＝file（csvの中身）
    人: tuple[str, ...] | None = None      # この表に載せた人の NO（作る口が付ける正本。出す.py は見出しの名から人を当てない）
    改行: str = "CRLF"                     # csvの中身 の行の終わり（形.改行たち）
    見出し: bool = True                    # csvの中身 に 1 行目（欄の名）を書くか。表 は見出しを持ったまま（照らしと出す.py が使う）
    クォート: str = "要る時"               # 要る時＝区切り・"・改行を含む字だけ " で囲む・いつも＝全部の字を囲む

    def csvの中身(self) -> bytes:
        if self.渡し方 != "CSV":
            raise ValueError(f"{self.物}: 渡し方が {self.渡し方}（CSV を作らない＝表に書く）")
        if not self.文字コード:
            raise ValueError(f"{self.物}: 文字コードが無い")
        if self.改行 not in 改行たち:
            raise ValueError(f"{self.物}: 改行「{self.改行}」は {'・'.join(改行たち)} の外")
        if self.クォート not in 取り込みのクォートたち:
            raise ValueError(f"{self.物}: クォート「{self.クォート}」は {'・'.join(取り込みのクォートたち)} の外")
        buf = io.StringIO(newline="")
        w = csv.writer(buf, delimiter=self.区切り, lineterminator=改行たち[self.改行],
                       quoting=csv.QUOTE_ALL if self.クォート == "いつも" else csv.QUOTE_MINIMAL)
        w.writerows(self.表 if self.見出し else self.表[1:])
        return buf.getvalue().encode(self.文字コード)


def _NOの並び(no: str):
    return (0, int(no), no) if no.isdigit() else (1, 0, no)


def 出さない項目() -> frozenset[str]:
    """芯の行のうち出す物（取り込み・支給控除一覧）に載せない項目＝残高（芯/計算 の `支給控除.出さない項目` が正本）。
    `社保の立て替えの残り` は支給でも控除でもない立て替えの残高＝月次が台帳（次の月の その月だけの指示）へ回す。"""
    from 芯.計算.支給控除 import 出さない項目 as 名たち
    return frozenset(名たち)


def 出さない項目の欄を止める(欄の対応, 向き: str) -> None:
    """欄の対応で 出さない項目 に欄を当てていたら止める（残高を給与ソフトの欄へ渡さない・受けて照らさない）。"""
    出さない = 出さない項目()
    for g in 欄の組たち(欄の対応):
        if getattr(g, 向き) and (当てた := [k for k in g.項目たち if k in 出さない]):
            raise ValueError(f"欄の対応: 「{'・'.join(当てた)}」は立て替えの残高（支給でも控除でもない）＝給与ソフトの欄「{g.欄}」へ当てない"
                             "（月次が台帳「その月だけの指示」の次の月の行へ回す。返しの額は 社保の立て替えの返し の欄へ当てる）")


def 委託の人を確かめる(委託の人) -> set[str]:
    """委託の人（NO の並び）を受ける。None・字 1 つ・dict は止める（渡し忘れを「居ない」と読まない・字を 1 字ずつの NO と読まない）。"""
    if 委託の人 is None or isinstance(委託の人, (str, bytes, dict)) or not hasattr(委託の人, "__iter__"):
        raise TypeError("委託の人 は業務委託の人の NO の並び（list・tuple・set）を明示で渡す（居なければ []）"
                        f"・{type(委託の人).__name__} は受けない（マスタの人.区分 から窓が渡す）")
    return {str(x) for x in 委託の人}


def 項目の形を確かめる(項目の形, 項目たち) -> dict:
    """支給控除一覧に書く項目の形（円・日・分・回）。dict でなければ・書く項目の形が欠ければ止める
    （形の無い項目を数のまま書くと、分の項目が 時間の書き方 でなく分の数で出る）。"""
    if not isinstance(項目の形, dict):
        raise TypeError("支給控除一覧 の 項目の形 は {項目: 円|日|分|回} の dict を明示で渡す"
                        f"・{type(項目の形).__name__} は受けない（マスタの支給控除の項目の形から窓が渡す）")
    欠け = [k for k in 項目たち if not str(項目の形.get(k) or "").strip()]
    if 欠け:
        raise ValueError(f"支給控除一覧: 項目の形 に「{'・'.join(欠け)}」の形（円・日・分・回）が無い"
                         "（数のまま書かない・窓が項目の形に足す）")
    return 項目の形


def _その月の人(通った: 関所を通った, 会社: str, 支給月: str) -> dict[str, dict[str, 行]]:
    支給月を確かめる(支給月)
    出さない = 出さない項目()
    人: dict[str, dict[str, 行]] = {}
    for r in 通ったかを確かめる(通った).行たち:
        if r.支給月 == 支給月 and _同社(r.会社, 会社) and r.項目 not in 出さない:
            人.setdefault(r.NO, {})[r.項目] = r
    return 人


def 通った行の値(通った: 関所を通った, 会社: str, 支給月: str) -> dict[str, dict[str, Decimal]]:
    """関所を通った行 → {NO: {項目: 値}}（締めの無い道＝賞与・明細が 取り込み の表の口へ渡す値。取り込みの入力は締めた勤怠の値の形 1 つ）。"""
    return {no: {k: r.値 for k, r in vals.items()} for no, vals in _その月の人(通った, 会社, 支給月).items()}


def _締めた勤怠を読む(締めた勤怠, 支給月: str) -> dict[str, dict[str, Decimal]]:
    """締めた勤怠の値 {NO: {項目: 数}} を確かめて読む。関所を通った（計算の行）は受けない＝取り込みは締めた勤怠から締めの時に出し、計算を待たない。
    値は数（Decimal）だけを受ける: 項目の形は 芯/集計/形.py の 語の単位 の 1 か所で渡す側（月次 `_数えた月の数`・`通った行の値`）が分け、
    数でない語（日付）は載せない。ここで値の型から形を推して字を数に直さない（数でない値は渡す側の形の誤り＝止める）。出さない項目は載せない。"""
    支給月を確かめる(支給月)
    if isinstance(締めた勤怠, 関所を通った) or not isinstance(締めた勤怠, dict):
        raise TypeError("取り込み の入力は 締めた勤怠 の値 {NO: {項目: 値}}"
                        f"・{type(締めた勤怠).__name__} は受けない（取り込みは締めの時に締めた勤怠から出す・計算の行を待たない）")
    出さない = 出さない項目()
    人: dict[str, dict[str, Decimal]] = {}
    for no, vals in 締めた勤怠.items():
        if not isinstance(vals, dict):
            raise TypeError(f"締めた勤怠 の {no} が {{項目: 値}} の dict でない")
        d = 人.setdefault(str(no), {})
        for k, v in vals.items():
            if k in 出さない or v is None:
                continue
            if isinstance(v, bool) or not isinstance(v, (Decimal, int)):
                raise TypeError(f"締めた勤怠 の {no} の「{k}」が数でない（{type(v).__name__}）＝形は 芯/集計/形.py の 語の単位 で分けて数だけを渡す")
            d[str(k)] = Decimal(v)
    return 人


def 取り込み(通った: 関所を通った, 会社: str, 支給月: str, 欄の対応, 形: 給与ソフトの形,
          時間の書き方: str | None = None, 氏名: dict | None = None, **kw) -> 出す物:
    """締めの無い道（賞与・明細）の口: 関所を通った行を値にして `締めた勤怠の取り込み` の表の口へ渡す（表の作り方は 1 つ）。
    月の取り込みはこの口を通らない＝`月次.月を締める` が締めた勤怠から `締めた勤怠の取り込み` で出す（計算を待たない）。"""
    return 締めた勤怠の取り込み(通った行の値(通った, 会社, 支給月), 会社, 支給月, 欄の対応, 形, 時間の書き方, 氏名, **kw)


def 締めた勤怠の取り込み(締めた勤怠: dict[str, dict[str, Decimal]], 会社: str, 支給月: str, 欄の対応, 形: 給与ソフトの形,
          時間の書き方: str | None = None, 氏名: dict | None = None,
          *, 委託の人: list[str] | tuple[str, ...] | set[str],
          今ある名: list[str] | tuple[str, ...], 履歴にある名: list[str] | tuple[str, ...], 渡さない人=()) -> 出す物:
    """給与ソフトへ渡す取り込みの表。1 人 1 行・欄は 対応の渡す欄 の並び（1 つの欄に幾つかの項目を当てた欄は、その人に在る項目を足す）。

    締めた勤怠: 締めた人の値 {NO: {項目: 値}}（`月次.月を締める` が締めの時に渡す＝計算を待たない。給与ソフトへ渡すタブの計算はパックの外）。
      関所を通った（計算の行）は受けない。締めの無い道（賞与・明細）は `取り込み`（`通った行の値` で値にする）を通る。

    氏名: 窓が渡す NO→氏名（形に氏名の欄がある時だけ使う。repo には置かない）。
    委託の人: 業務委託の人の NO（`月次.月を回す` は口がマスタ「社員」の 人.区分＝委託 から組む・必須＝既定は無い。居なければ [] を明示で渡す）。
      渡し忘れを「委託の人は居ない」と読むと委託の人が雇用として給与ソフトへ渡るので止める（`委託の人を確かめる`）。
      載せるかは 形.委託も取り込む（事務所のルール「給与ソフトと取り込みの形」）。その月に委託の人が居て 形 に書いていなければ止まる。
    渡さない人: その給与ソフトへ入れない人の NO（`形.渡さない人を組む`＝9_勤怠ツール・給与ソフトとの字の対応 の人の行 給与ソフトへ＝`渡さない`。`月次.月を回す` は口が組む）。
    載せなかった人（委託・渡さない人）は行も `空の欄` も出さず、`渡さなかった人` と訳（`渡さなかった訳`）に返す。
    """
    形 = 形を組む(形)  # 窓が渡した形（dict でもよい）。名・鍵の欄・文字コードが無ければ止まる
    委託の人 = 委託の人を確かめる(委託の人)
    出さない項目の欄を止める(欄の対応, "渡す")
    対応 = [g for g in 欄の組たち(欄の対応) if g.渡す]
    分の欄 = [g.欄 for g in 対応 if g.形 == "分"]
    if 分の欄:   # 分の欄を書くなら 時間の書き方 は要る（黙って書き方を選ばない・途中まで書いて落ちない）
        try:
            時間の書き方を読む(時間の書き方)
        except ValueError as e:
            if getattr(e, "返り", None) is not None:
                raise   # 選べる値の外＝返り（選べる値の外の返り）を持ったまま呼ぶ側（LLM）へ返す（訳を包み直して返りを落とさない）
            raise ValueError(f"分の欄 {'・'.join(分の欄)} を書くのに 時間の書き方 が使えない: {e}") from None
    人 = _締めた勤怠を読む(締めた勤怠, 支給月)
    外す = {str(x) for x in 渡さない人}
    その月の委託 = sorted(委託の人 & {str(n) for n in 人})
    if その月の委託 and 形.委託も取り込む is None:
        raise ValueError(f"{形.名}: 委託の人（{'・'.join(その月の委託)}）が居るのに 委託も取り込む が無い"
                         "（事務所のルール「給与ソフトと取り込みの形」に はい／いいえ で書く）")
    if not 形.委託も取り込む:
        外す |= 委託の人
    頭 = [形.鍵の欄]
    if 形.氏名の欄:
        頭.append(形.氏名の欄)
    頭 += [g.欄 for g in 対応] + list(形.後ろの欄)
    表 = [tuple(頭)]
    空 = []
    渡す項目 = {k for g in 対応 for k in g.項目たち}
    載せない = []
    渡さなかった = []
    訳 = []
    渡さないNO = {str(x) for x in 渡さない人}
    for no in sorted(人, key=_NOの並び):
        if no in 外す:
            渡さなかった.append(no)
            訳.append((no, "給与ソフトへ渡さない（9_勤怠ツール・給与ソフトとの字の対応）" if no in 渡さないNO
                       else "委託（委託も取り込む＝いいえ）"))
            continue
        vals = 人[no]
        row = [no]
        if 形.氏名の欄:
            row.append(str((氏名 or {}).get(no, "")))
        for g in 対応:
            ある = [vals[k] for k in g.項目たち if k in vals]
            if not ある:   # 足す欄はその人に在る項目だけを足す（時給の人は時給・月給の人は基本給）。どれも無ければ空
                row.append("")
                空.append(f"{no} {g.欄}")
            else:
                row.append(字にする(sum(ある, Decimal(0)), g.形, 時間の書き方))
        row += [""] * len(形.後ろの欄)
        表.append(tuple(row))
        for k in vals:
            if k not in 渡す項目 and k not in 載せない:
                載せない.append(k)
    物 = "賞与の取り込み" if 賞与か(支給月) else "取り込み"
    return 出す物(物=物, 名=名を付ける(物, 会社, 支給月, 今ある名, 履歴にある名), 表=tuple(表),
               文字コード=形.文字コード, 区切り=形.区切り, 空の欄=tuple(空), 載せなかった項目=tuple(載せない),
               渡し方=形.渡し方, 渡さなかった人=tuple(渡さなかった), 渡さなかった訳=tuple(訳),
               改行=形.改行, 見出し=形.取り込みの見出し == "あり", クォート=形.取り込みのクォート,
               人=tuple(no for no in sorted(人, key=_NOの並び) if no not in 外す))


def 支給控除一覧(通った: 関所を通った, 会社: str, 支給月: str, 項目の並び=(),
            時間の書き方: str | None = None, 氏名: dict | None = None,
            *, 項目の形: dict, 委託の人: list[str] | tuple[str, ...] | set[str],
            今ある名: list[str] | tuple[str, ...], 履歴にある名: list[str] | tuple[str, ...]) -> list[出す物]:
    """雇用（縦）と業務委託（縦）。A 列が項目・列が人・最後が合計。委託の人が居なければ業務委託は出さない。

    項目の並び: マスタの支給控除の項目の並び。並びに無い項目は後ろに出た順で足す（黙って落とさない）。
    項目の形: 項目→形（円・日・分・回）。必須（既定は無い）。分は 時間の書き方 で書く。書く項目の形が欠ければ止める（数のまま書かない）。
    委託の人: 業務委託の人の NO（必須・居なければ []）。渡し忘れを「居ない」と読むと委託の人が雇用の表に混ざるので止める。
    今ある名・履歴にある名: 置き場（2_出す物/・9_履歴/）の名の字の list か tuple（どの物の名も混ざってよい＝名と版が物ごとに選ぶ）。
    必ず名で渡す（前の版が無ければ []）。渡さない・物 → 名の並び の dict（前の形）・字でない中身は止める＝名と版.名を付ける。
    """
    委託 = 委託の人を確かめる(委託の人)
    人 = _その月の人(通った, 会社, 支給月)
    項目の形を確かめる(項目の形, sorted({k for v in 人.values() for k in v}))
    out = []
    for 物, 誰 in (("支給控除一覧_雇用", [n for n in 人 if n not in 委託]),
                  ("支給控除一覧_業務委託", [n for n in 人 if n in 委託])):
        if 物.endswith("業務委託") and not 誰:
            continue
        誰 = sorted(誰, key=_NOの並び)
        並び = list(dict.fromkeys(項目の並び))
        for no in 誰:
            for k in 人[no]:
                if k not in 並び:
                    並び.append(k)
        表 = [tuple(["項目"] + 誰 + ["合計"])]
        if 氏名:
            表.append(tuple(["氏名"] + [str(氏名.get(no, "")) for no in 誰] + [""]))
        for k in 並び:
            vals = [人[no][k].値 if k in 人[no] else None for no in 誰]
            if all(v is None for v in vals):
                continue
            形 = 項目の形[k]
            書く = (lambda v: 字にする(v, 形, 時間の書き方))
            計 = sum((v for v in vals if v is not None), Decimal(0))
            表.append(tuple([k] + ["" if v is None else 書く(v) for v in vals] + [書く(計)]))
        out.append(出す物(物=物, 名=名を付ける(物, 会社, 支給月, 今ある名, 履歴にある名),
                       表=tuple(表), 人=tuple(誰)))
    return out
