"""月の管理表を、保存された実物から読み直す。集計・給与計算・締めは呼ばない。

計算の対象と期間は既存の段の解決・入口の文脈から引く。状態を再現するために持つ物は
対象の鍵、意味のある入力の指紋、保存した証拠への参照だけ（金額の写しは持たない）。
原本の必要数・実送付・ソフト取込・最終納品は、実施した口の記録が無ければ推さない。
"""
from __future__ import annotations

import datetime as _dt
import hashlib
import importlib.util
import json
import re
import sys
from copy import deepcopy
from pathlib import Path

import drive口
from 初期設定 import 型の口
from 管理表 import 管理表 as 表
from 芯 import 支給月の字
from 芯.字 import 会社の照らし字 as _社字, 同じ会社か


def 指紋(値) -> str:
    """並び替えや数値の Python 型で変わらない、意味のある値の指紋。"""
    def そろえる(x):
        if isinstance(x, dict):
            return {str(k): そろえる(v) for k, v in sorted(x.items(), key=lambda a: str(a[0]))}
        if isinstance(x, (list, tuple, set)):
            xs = [そろえる(v) for v in x]
            return sorted(xs, key=lambda a: json.dumps(a, ensure_ascii=False, sort_keys=True))
        return str(x if x is not None else "")
    return hashlib.sha256(json.dumps(そろえる(値), ensure_ascii=False, sort_keys=True,
                                    separators=(",", ":")).encode()).hexdigest()


def 鍵たち(値) -> list[str]:
    if isinstance(値, (list, tuple, set)):
        return sorted({str(x).strip() for x in 値 if str(x).strip()})
    if not str(値 or "").strip():
        return []
    try:
        x = json.loads(str(値))
        if isinstance(x, list):
            return 鍵たち(x)
    except (ValueError, TypeError):
        pass
    import re
    return sorted(set(filter(None, re.split(r"[、,・\s]+", str(値).strip()))))


def _月(v) -> str:
    x = 支給月の字.読む(v)
    return 支給月の字.字にする(*x, "年月") if x else ""


def _行(格子) -> list[dict]:
    if not 格子:
        return []
    h = [str(c) for c in 格子[0]]
    return [{k: r[i] if i < len(r) else "" for i, k in enumerate(h) if k}
            for r in 格子[1:] if any(str(c) for c in r)]


def 置き場をそろえる(口, 置き場: dict, 支給年月: str) -> dict:
    """会社の置き場でも月の置き場でも読む。無い月のフォルダを作らない。"""
    p = dict(置き場)
    p.setdefault("台帳", p.get(型の口.台帳の名(int(支給年月[:4]))))
    p.setdefault("事務所", p.get(型の口.Driveの名("管理表")))
    if 型の口.名("月ごと") in p or 型の口.名("決まり") in p:
        from 出口 import 出す
        月の置き場, _ = 出す.出す置き場へ(口, p, f"{支給年月[:4]}-{支給年月[4:]}")
        p.update(月の置き場)
    return p


_意味でない列 = {"氏名", "備考", "メモ", "更新日", "記録日", "直した訳", "問いの番号", "原本の名前",
             "原本リンク", "締めた日", "締めた時のパックの版", "締め直しの理由", "パックの版",
             "曜日", "出勤の時刻", "退勤の時刻", "休憩の合計", "労働の合計"}


def _意味の行(r):
    return {k: v for k, v in r.items() if k not in _意味でない列 and not str(k).startswith("_")}


def _順序を残す(v):
    """台帳行の集合と異なり、設定の段・出力の欄順は並べ替えにも意味がある。"""
    if isinstance(v, dict):
        return {k: _順序を残す(x) for k, x in v.items()}
    if isinstance(v, (list, tuple)):
        return {"並びの位置": {str(i): _順序を残す(x) for i, x in enumerate(v)}}
    return v


def _その人(d, 会社, no):
    return next((v for k, v in (d or {}).items()
                 if isinstance(k, tuple) and len(k) >= 2 and 同じ会社か(str(k[0]), 会社) and str(k[1]) == no), {})


def _日(v):
    from 芯.計算.形 import 日付にそろえる
    from datetime import date
    s = 日付にそろえる(v)
    if s is None:
        raise ValueError("参照する勤怠の日付を確定できない")
    return date.fromisoformat(s)


def _日の範囲(v, 始め, 終わり):
    """休日の設定に並ぶ未来の日を当月の意味に混ぜない。読めない字は落とさない。"""
    if isinstance(v, dict):
        return {k: x for k, x in v.items() if 始め <= _日(k) <= 終わり}
    return [x for x in (v or ()) if 始め <= _日(x) <= 終わり]


def _暦の参照期間(規則, 始め, 終わり, 用途, 名):
    """給与の正本が年の暦を読む設定だけ年内を含め、会社の暦の複製は当月に限る。"""
    from datetime import date
    from 芯.計算.形 import 区分か, 給与の部品
    from 芯.計算.支給控除 import 時間の値
    if 始め is None or 用途 != "給与" or 名 != "時間.暦":
        return 始め, 終わり
    if 区分か(規則, "役員") or 給与の部品(規則) == frozenset({"委託"}):
        return 始め, 終わり
    # 一人.月の所定 は年平均の選択で同年全体を読む。固定時間も同じ年平均と
    # 照らして入力の取り違えを検査するため、固定値だけで依存を切らない。
    時間の出し方 = 規則.get("時間.月の所定時間の出し方")
    固定の検査 = (時間の出し方 == "固定の値" and
              bool(時間の値(規則.get("時間.月の所定時間"), "時間.月の所定時間")))
    年を使う = (規則.get("時間.月の所定日数の出し方") == "年平均" or
             時間の出し方 == "年平均" or 固定の検査)
    if (規則.get("日割.割る数") == "年平均の所定日数" and
            規則.get("日割.入退社") not in (None, "", "しない", "時間割り")):
        入 = _日(規則["人.入社日"]) if 規則.get("人.入社日") else 始め
        退 = _日(規則["人.退職日"]) if 規則.get("人.退職日") else 終わり
        a, b = max(始め, 入), min(終わり, 退)
        年を使う |= a <= b and (a, b) != (始め, 終わり)
    if 年を使う:
        return min(始め, date(終わり.year, 1, 1)), max(終わり, date(終わり.year, 12, 31))
    return 始め, 終わり


def _日別の型(行たち):
    """芯の決まり.引くが表Aの当該人・参照期間の行から選ぶ型の集合。"""
    return {str(r.get("勤務の型") or "").strip() for r in 行たち} - {""}


def _規則の意味(規則, 月, 始め, 終わり, 用途, *, 日の型=()):
    """解決済みの本人の値と、実際に日別で読む勤務型・暦の範囲だけを残す。"""
    from 芯 import 設定
    from 芯.計算.支給控除 import 住民税の読む名と年度
    設定表 = 設定.表()
    out = {}
    for k, v in 規則.items():
        if k == "勤務の型":
            # 段の解決は会社の全型を各人へ同梱する。既定型は既に上の段へ
            # 重なっている。日別の型を読むのは集計だけで、給与はその結果を使う。
            if 用途 != "勤怠":
                continue
            out[k] = {型: _規則の意味(x, 月, 始め, 終わり, 用途)
                      for 型, x in v.items() if 型 in 日の型}
            continue
        読む所 = 設定表.get(k, {}).get("読む所", ())
        if 用途 == "賞与" and (not str(k).startswith(("人.", "社保.", "雇保.", "源泉.", "年齢.")) or
                              k in ("社保.標準報酬", "社保.厚年の標準報酬", "社保.徴収の月", "社保.二以上事業所の按分")):
            continue
        if 用途 == "勤怠" and "集計" not in 読む所:
            continue
        if 用途 == "給与" and (str(k).startswith("出口.") or (読む所 and set(読む所) <= {"有給"})):
            continue
        if k in 設定.年度つき():
            選ぶ = 住民税の読む名と年度(月, 規則.get("住民税.控除の月"))
            if 選ぶ and 選ぶ[0] != k:
                continue
            if 選ぶ and isinstance(v, dict):
                v = {str(選ぶ[1]): 設定.年度の額(k, v, 選ぶ[1])}
        if k in ("時間.暦", "時間.会社の暦") and isinstance(v, dict) and 始め is not None:
            a, b = _暦の参照期間(規則, 始め, 終わり, 用途, k)
            v = {**v, "会社の休み": _日の範囲(v.get("会社の休み", []), a, b)}
        out[k] = _順序を残す(v)
    return out


def _人の文脈(文脈, no, 始め, 終わり):
    型 = str((文脈.get("人の型") or {}).get(no, ""))
    out = {k: (文脈.get(k) or {}).get(no) for k in
           ("人の型", "人の区分", "在籍", "出勤簿が無い")}
    out["休日"] = _日の範囲(文脈.get("休日", []), 始め, 終わり)
    out["人の休日"] = _日の範囲((文脈.get("人の休日") or {}).get(no, {}), 始め, 終わり)
    out["型の休日"] = _日の範囲((文脈.get("型の休日") or {}).get(型, {}), 始め, 終わり)
    out["型の日またぎの線"] = (文脈.get("型の日またぎの線") or {}).get(型)
    out["所定の無い人"] = no in (文脈.get("所定の無い人") or ())
    out["シフトの型"] = 型 in (文脈.get("シフトの型") or ()) or "*" in (文脈.get("シフトの型") or ())
    return out


def _前の境界(規則, 始め):
    """当月にかかる週・4週の塊と、その頭にまたがる夜勤の2日だけ。"""
    from datetime import timedelta
    from 芯.集計 import 月 as 集計の月
    from 芯.集計.形 import 決まり
    決 = 決まり(規則)
    if not 規則.get("時間.週の起算"):
        raise ValueError("時間.週の起算 が空（週の頭が決まらない）")
    頭 = 集計の月.週の頭(始め, 規則["時間.週の起算"])
    方, 括弧 = 集計の月.法定休日の決め方(決)
    if 方 == "4週4休":
        起 = 集計の月.四週の起算日(決, 括弧)
        if 起 is None:
            raise ValueError("4週の休日を参照する起算日が未確認")
        起 = _日(起)
        頭 = min(頭, 起 + timedelta(days=((始め - 起).days // 28) * 28))
    return 頭 - timedelta(days=2)


def _前の勤怠の元(会社, no, 月, 規則, 始め, 年を読む):
    """月次._前の期間の行 と同じ元を選び、当月へ届く境界の日に限る。"""
    import 月次
    前月 = 月次._前の支給月の字(月)
    下 = _前の境界(規則, 始め)
    # 当年に無い前の年の台帳は「空の行」ではない。入社前なら参照そのものが不要。
    入社 = 規則.get("人.入社日")
    if 入社 and _日(入社) >= 始め:
        return {}
    今 = 年を読む(月)
    前 = 年を読む(前月)
    A, B = 月次._前の期間の行(今.get("確定した勤怠", []), 今.get("確定した勤怠の区間", []),
                           前.get("確定した勤怠", []) if 前月[:4] != 月[:4] else [],
                           前.get("確定した勤怠の区間", []) if 前月[:4] != 月[:4] else [], 会社, 月)
    return {k: [_意味の行(a) for a in rows if str(a.get("NO", "")) == no and 下 <= _日(a.get("日付")) < 始め]
            for k, rows in (("確定した勤怠", A), ("確定した勤怠の区間", B))}


def _フレックスの元(会社, no, 月, 規則, 始め, 線, 年を読む, 月を解く):
    """過去の集計を呼ばず、既存の清算処理が再集計する月の入力を控える。"""
    import 月次
    if not 月次._フレックスの長い清算か((会社, no), 規則, 会社):
        return []
    from 芯.集計.月 import 期間の日付
    起, 末 = 期間の日付(規則["時間.フレックスの清算期間"])
    if 起 is None or 末 is None:
        raise ValueError("フレックスの清算期間が未確認")
    上限 = (線.get("見張り") or {}).get("時間.フレックスの清算の月の上限",
              線.get("時間.フレックスの清算の月の上限"))
    if 上限 is None:
        raise ValueError("フレックスの過去月を参照する上限が未確認")
    if 起 >= 始め:
        return []
    out, 前 = [], 月
    for _ in range(int(上限) - 1):
        前 = 月次._前の支給月の字(前)
        決, 前線, _, a, b = 月を解く(前)
        if b < 起:
            break
        if not (起 <= a <= b < 始め):
            continue
        d = _その人(決, 会社, no)
        if not d or not 月次._フレックスの長い清算か((会社, no), d, 会社):
            raise ValueError(f"{前}: フレックスの当時の決まりを確定できない")
        台 = 年を読む(前)
        rows = {k: [_意味の行(x) for x in 台.get(k, []) if str(x.get("NO", "")) == no and _月(x.get("支給月")) == _月(前)]
                for k in ("確定した勤怠", "確定した勤怠の区間", "締まった勤怠")}
        if not rows["確定した勤怠"] or not any(x.get("締めの状態") == "締めた" for x in rows["締まった勤怠"]):
            raise ValueError(f"{前}: 清算に必要な確定した勤怠・締めの記録が未確認")
        境界 = _前の勤怠の元(会社, no, 前, d, a, 年を読む)
        日たち = [*rows["確定した勤怠"], *境界.get("確定した勤怠", [])]
        下 = min([a, *(_日(x["日付"]) for x in 境界.get("確定した勤怠", []))])
        out.append({"支給月": 前, "規則": _規則の意味(d, 前, 下, b, "勤怠", 日の型=_日別の型(日たち)), "台帳": rows,
                    "法の線": {k: v for k, v in 前線.items() if k != "出所"},
                    "前の境界": 境界})
    return out


def _平均賃金を参照する(規則, 人, 入力, 日の行):
    """日額の明答はそこで終える。休業・年休の実在、部品の単価の元を読む。"""
    from 芯.計算.形 import 固定月給で勤怠を使わないか
    if "平均賃金.日額" in 入力:
        return False
    if 固定月給で勤怠を使わないか({**規則, **人}) is True:
        日の行 = ()  # 管理用の勤怠は給与の依存にしない。部品の式の検査は残す。
    年休 = any(x.get("休暇の種類") == "年休" for x in 日の行)
    休業 = any(x.get("日の種類") == "休職・休業" for x in 日の行)
    if 年休 and 規則.get("有給.1日の賃金") == "平均賃金":
        return True
    for row in [*(規則.get("項目.行") or []), *(人.get("項目.行") or [])]:
        if row.get("単価の元") != "平均賃金":
            continue
        q = str(row.get("数量の元", ""))
        if q == "勤怠の数:休業" and not 休業:
            continue
        if q.startswith("勤怠の数:年休") and not 年休:
            continue
        return True
    return False


def _平均賃金の元(会社, no, 月, 規則, 年を読む, 月を解く):
    """金額を計算せず、正本の前3支給月の記録・由来・締めを検証する。"""
    from decimal import Decimal, InvalidOperation
    import 月次
    out, 前 = [], 月
    入社 = _日(規則["人.入社日"]) if 規則.get("人.入社日") else None
    for _ in range(月次._平均賃金の月の数):
        前 = 月次._前の支給月の字(前)
        台 = 年を読む(前)
        if "平均賃金の元" not in 台:
            raise ValueError(f"{前}: 平均賃金の元のタブが未確認")
        rows = [x for x in 台["平均賃金の元"] if str(x.get("NO", "")) == no and _月(x.get("支給月")) == _月(前)]
        if not rows and 入社 and 入社 > 月を解く(前)[4]:
            continue
        if len(rows) != 1:
            raise ValueError(f"{前}: 平均賃金の元を1行に確定できない")
        row = rows[0]
        if row.get("記録の元") not in ("計算", "移行") or str(row.get("元の仮") or "").strip():
            raise ValueError(f"{前}: 平均賃金の由来・確定を確認できない")
        try:
            値 = [Decimal(str(row.get(k, "")).replace(",", "")) for k in 月次._平均賃金の元の列]
        except InvalidOperation as e:
            raise ValueError(f"{前}: 平均賃金の元に読めない数がある") from e
        if not all(x.is_finite() and x >= 0 for x in 値):
            raise ValueError(f"{前}: 平均賃金の元に有限の0以上でない数がある")
        締め = [x for x in 台.get("締まった勤怠", []) if str(x.get("NO", "")) == no and _月(x.get("支給月")) == _月(前)]
        if row.get("記録の元") == "計算" and not any(x.get("締めの状態") == "締めた" for x in 締め):
            raise ValueError(f"{前}: 平均賃金の元を保存した月の締めが未確認")
        out.append({"支給月": 前, "元": _意味の行(row),
                    "締め": [_意味の行(x) for x in 締め] if row.get("記録の元") == "計算" else []})
    return out


def _給与の法の元(規則, 月, 終わり, 支給日, *, 賞与=False, 始め=None):
    """式を回さず、該当日・該当する保険/部品の表だけを正本から引く。"""
    from 芯.計算 import 引く口, 法の線の読み方
    from 芯.計算.形 import 給与の部品, 区分か
    from 芯.計算.支給控除 import 保険料の月, 産休育休の免除
    品 = 給与の部品(規則)
    if 品 is None:
        raise ValueError("給与の部品を決める人の区分が未確認")
    out = {}
    def 読む(名, 日, **鍵):
        out[名 + json.dumps(鍵, ensure_ascii=False, sort_keys=True)] = _順序を残す(引く口.引く(名, 日, **鍵).値)
    if set(品) != {"委託"}:
        読む("源泉_月額表", 支給日)
        if 賞与:
            読む("源泉_賞与の月額表の月数", 支給日)
            読む("源泉_賞与の算出率", 支給日)
    if "委託" in 品 and 規則.get("源泉.報酬") != "対象でない" and 規則.get("委託.社保と源泉の元に入れる") != "入れる":
        読む("源泉_報酬", 支給日)
    if not 賞与 and "雇用" in 品:
        読む("最低賃金", 終わり, 都道府県=規則.get("会社.事業場の都道府県"))
    if 賞与:
        # 標準賞与額の上限は未加入・0円の人にも賞与の正本が読む。
        for 制度 in ("健保", "厚年"):
            読む("標準賞与額の上限", 支給日, 制度=制度)
    if 規則.get("雇保.加入") == "加入" and not 区分か(規則, "役員") and set(品) != {"委託"} and 規則.get("雇保.本人負担率") in (None, ""):
        読む("雇保の率", 支給日 if 賞与 else 終わり, 事業の種類=規則.get("雇保.事業の種類"))
    if 規則.get("社保.加入") == "加入" and set(品) != {"委託"}:
        y, m = map(int, 月.split("-"))
        ym = (y, m) if 賞与 else 保険料の月(y, m, 規則.get("社保.徴収の月"))
        基準 = f"{ym[0]:04d}-{ym[1]:02d}"
        免除, 不明 = 産休育休の免除(規則, ym, 賞与)
        if 不明:
            raise ValueError("社会保険の免除期間を確定できない")
        外 = ((規則.get("社保.取得日") and 基準 < str(規則["社保.取得日"])[:7]) or
              (規則.get("社保.喪失日") and 基準 >= str(規則["社保.喪失日"])[:7]))
        if not 免除 and not 外:
            for 制度 in ("健保", "厚年"):
                読む("標準賞与額の上限" if 賞与 else "標準報酬月額", 支給日 if 賞与 else 基準, 制度=制度)
            for 名 in ("子ども子育て支援金", "厚年の率"):
                読む(名, 基準)
            読む("法の線", 終わり, 線="社保の年齢")
            if not (isinstance(規則.get("社保.組合の率"), dict) and 規則["社保.組合の率"]):
                読む("健保_協会けんぽ", 基準, 都道府県=規則.get("社保.健保の支部"))
                読む("介護_協会けんぽ", 基準)
    # 日付で選ぶ法の線。将来の法の改定・他地域の表全体を指紋にしない。
    for n, (線, _, _) in 法の線の読み方.読み方.items():
        if n in 規則 and (not 賞与 or n.startswith("年齢.")):
            読む("法の線", 終わり, 線=線)
    if not 賞与 and 始め is not None:
        from 芯.計算 import 暦
        from 芯.計算.支給控除 import 皆勤の会社の暦
        for 名 in ("時間.暦", "時間.会社の暦"):
            v = 規則.get(名)
            if (not isinstance(v, dict) or "シフト" in v or
                    v.get("祝日", 暦.祝日の既定) != 暦.祝日の扱い[0] or
                    (名 == "時間.会社の暦" and 規則.get("手当.皆勤の条件") != 皆勤の会社の暦)):
                continue
            a, b = _暦の参照期間(規則, _日(始め), _日(終わり), "給与", 名)
            # 日数・給与を数えず、実際の暦の範囲に入る祝日だけを読む。
            祝 = set().union(*(暦.祝日(y)[0] for y in range(a.year, b.year + 1)))
            out[名 + "の祝日"] = {"期間": [str(a), str(b)], "日": sorted(str(x) for x in 祝 if a <= x <= b)}
    return out


def _有給の成果物の元(会社, 月, r, マスタ, 年を読む):
    """有給を計算せず、正本の入力・対象選択・取得/出勤率の参照期間だけを読む。"""
    from datetime import timedelta
    import 月次
    有給 = 月次.有給
    y = 月次.繋.有給の入力(月, 会社, r, 社員=マスタ.get("社員", ()))
    inp = y["入力"]
    基準 = _日(inp["基準の日"])
    法 = 有給.法の表(基準)
    会社値 = inp["会社の値"]
    仮 = {str(a.get("NO")) for a in y.get("仮の値", [])}
    元, 読めない = {}, {}
    # 前の年が登録されていなくても、必要期間が今年だけなら今年の元を利用できる。
    今 = 年を読む(月).get("確定した勤怠", [])
    try:
        前 = 年を読む(f"{int(月[:4]) - 1}-12").get("確定した勤怠", [])
    except (KeyError, ValueError):
        前 = []
    全 = 月次._前と今をつなぐ(前, 今, 会社)
    対象 = []
    for p in inp["人"]:
        no = str(p["NO"])
        if 有給._有給の外か(p.get("人.区分")):
            continue
        try:
            退 = _日(p["退職日"]) if p.get("退職日") else None
            if 退 and 退 < 基準:
                continue
        except ValueError:
            pass  # 退職日が読めない人を対象から消さない。
        対象.append(no)
        try:
            if no in 仮:
                raise ValueError("有給の入力に未確認の値がある")
            入 = _日(p.get("入社日"))
            残高日 = _日(p["有給の始めの日"]) if p.get("有給の始めの日") else None
            揃 = 会社値.get("有給.揃えた日") if 会社値.get("有給.付与の基準日") in 有給.揃える値 else None
            if 揃 and not 有給.揃えた日の形か(揃):
                raise ValueError("有給を揃える日が未確認")
            grants = 有給.付与の日たち(入, 基準, 揃, 法, 会社値.get("有給.付与の基準日") == 有給.揃える値[1])
            期間 = [(max(入, 残高日 + timedelta(days=1) if 残高日 else 入), 基準)]
            前付与 = 入
            for 付与日, _, _ in grants:
                if not 残高日 or 付与日 > 残高日:
                    期間.append((前付与, 付与日 - timedelta(days=1)))
                前付与 = 付与日
            # 年5日の取得・繰越も出力に使う。生きている付与の始めより後の取得だけが現在の数を変える。
            法たち = {str(基準): 法}
            下 = min(a for a, _ in 期間)
            for 付与日, _, _ in grants:
                法たち[str(付与日)] = 有給.法の表(付与日)
                if 有給.時効の日(付与日, int(法たち[str(付与日)]["時効の年"])) >= 基準:
                    下 = min(下, 付与日)
            rows = [x for x in 全 if str(x.get("NO", "")) == no and 下 <= _日(x.get("日付")) <= 基準]
            # _揃っているか は必要な日の有無だけの検査。日数や賃金を集計しない。
            日たち = 有給.台帳を読む(rows)
            if 日たち["重なり"].get(no):
                raise ValueError("有給の参照期間に同じ日の勤怠が複数ある")
            for a, b in 期間:
                有給._揃っているか(日たち["日"].get(no, {}), a, b, "月の状態で有給の参照範囲を確認する")
            # 有給の表が出す「次の付与」は既存の付与日選択だけを使う（日数計算はしない）。
            次 = 有給.付与の日たち(入, 有給.月を足す(基準, 13), 揃, 法, 会社値.get("有給.付与の基準日") == 有給.揃える値[1])
            次 = next((d for d, _, _ in 次 if d > 基準), None)
            if 次:
                法たち[str(次)] = 有給.法の表(次)
            列 = {"支給月", "会社", "NO", "日付", "日の種類", "休暇の種類", "休暇の単位", "休暇の時間",
                  "読み取りの確かめ", "確認"}
            元[no] = {"基準": str(基準), "人": _順序を残す(p), "会社の値": _順序を残す(会社値),
                       "勤怠": [{k: v for k, v in x.items() if k in 列} for x in rows],
                       "法": _順序を残す(法たち)}
        except Exception as e:
            読めない[no] = [f"有給の参照範囲が未確認: {type(e).__name__}: {e}"]
    return sorted(対象), 元, 読めない


def _成果物の指紋を組む(口, out, 会社, 月, 回, マスタ, r, 年を読む):
    """給与の意味と分けて、表示名・欄順・ソフトの形・有給だけの参照を記録する。"""
    import 月次
    from dataclasses import asdict
    from 出口 import 形
    from 初期設定 import 対応表 as 対応の口
    対象, p = out["対象の鍵"], out["置き場"]
    names = 月次._氏名(マスタ, 会社)
    委託 = set(月次._委託の人(マスタ, 会社))
    物の対象 = {"支給控除一覧_雇用": sorted(set(対象) - 委託),
                "支給控除一覧_業務委託": sorted(set(対象) & 委託), "明細": 対象}
    out["成果物対象の鍵"] = 物の対象
    # 標準の出す口は雇用一覧を空でも作り、給与の月は有給も必ず作る。
    # 委託は該当する人が居る時だけ。未保存の種類も必要数から消さない。
    out["必要な成果物"] = ["賞与の取り込み" if 回 == "賞与" else "取り込み", "支給控除一覧_雇用"]
    if 物の対象["支給控除一覧_業務委託"]:
        out["必要な成果物"].append("支給控除一覧_業務委託")
    if 回 == "月":
        out["必要な成果物"].append("有給休暇管理表")
    out["成果物の人の版"], out["成果物の版"], out["成果物の読めない"] = {}, {}, {}
    # 標準の 出す._出口を組む は明細を構成しない。直呼びの任意の出口.明細を推測しない。
    out["成果物の読めない"]["明細"] = {"*": ["任意の明細の出力設定（実行時の出口.明細）が未確認"]}
    作る元 = {}
    try:
        書き方 = 月次._時間の書き方(月次._その会社(r["決まり"], 会社))
        for 物 in ("支給控除一覧_雇用", "支給控除一覧_業務委託"):
            作る元[物] = {"時間の書き方": 書き方}
    except Exception as e:
        for 物 in ("支給控除一覧_雇用", "支給控除一覧_業務委託"):
            out["成果物の読めない"][物] = {no: [f"出力形式が未確認: {type(e).__name__}"] for no in 物の対象[物]}
    try:
        d = 形.形をmdから読む(口.字を読む(p["事務所のルール"]), (会社, p["顧客ID"]), p.get("会社の一覧"))
        型 = 形.形を組む(d)
        対応 = 対応の口.読む(マスタ.get("対応表") or [], 会社)
        外 = set(形.渡さない人を組む(会社, マスタ.get("対応表") or []))
        if 型.委託も取り込む is not True:   # 無い（未確認）時は月次がその委託の人だけ止める＝取り込みに載らない（月は落とさない）
            外 |= 委託
        物 = "賞与の取り込み" if 回 == "賞与" else "取り込み"
        物の対象[物] = sorted(set(対象) - 外)
        欄 = 形.欄の対応を組む(会社, 月次.段.行たち(マスタ.get("支給控除の項目", ())),
                            マスタ.get("対応表") or [], 支給月=月)
        作る元[物] = {"形": _順序を残す(asdict(型)), "欄": _順序を残す(欄),
                       "時間の書き方": 月次._時間の書き方(月次._その会社(r["決まり"], 会社))}
    except Exception as e:
        物 = "賞与の取り込み" if 回 == "賞与" else "取り込み"
        out["成果物の読めない"][物] = {no: [f"取り込みの形・対応が未確認: {type(e).__name__}"] for no in 対象}
        対応 = {"人": {}}
    for 物, 共通 in 作る元.items():
        人の版 = {}
        for no in 物の対象[物]:
            if not out["人の版"].get(no):
                out["成果物の読めない"].setdefault(物, {})[no] = ["給与の現在の入力を確認できない"]
                continue
            人の対応 = (対応.get("人") or {}).get(no, {})
            人の版[no] = 指紋({"給与": out["人の版"][no], "氏名": names.get(no, ""), "形": 共通,
                              "ソフトの番号": 人の対応.get("給与ソフトでの字", "") if "取り込み" in 物 else ""})
        out["成果物の人の版"][物] = 人の版
        if set(人の版) == set(物の対象[物]):
            out["成果物の版"][物] = 指紋({"対象": 物の対象[物], "人": 人の版, "形": 共通})
    if 回 == "賞与":
        return
    物 = "有給休暇管理表"
    try:
        ids, 元, 読めない = _有給の成果物の元(会社, 月, r, マスタ, 年を読む)
        物の対象[物] = ids
        out["成果物の読めない"][物] = 読めない
        out["成果物の人の版"][物] = {no: 指紋(v) for no, v in 元.items()}
        if set(元) == set(ids):
            out["成果物の版"][物] = 指紋({"対象": ids, "人": out["成果物の人の版"][物]})
    except Exception as e:
        out["成果物の読めない"][物] = {"*": [f"有給の対象・期間が未確認: {type(e).__name__}: {e}"]}


def 入力を読む(口, 置き場: dict, 支給年月: str, 回: str) -> dict:
    """計算を回さず、その月に効く対象・入力・過去の依存だけを読む。

    読めない人の指紋は作らず、その人の理由を別に返す。未知を空・0で指紋化しない。
    賞与は支給一覧が分母で、給与の締め日・勤怠期間・年の有給台帳を必要としない。
    """
    import 月次
    from drive口 import 置き場 as 置
    from 出口 import 出す
    from 芯.計算 import 暦
    from 芯.集計.法の線の橋 import 法の線を引く
    p = 置き場をそろえる(口, 置き場, 支給年月)
    out = {"対象の鍵": None, "勤怠対象の鍵": None, "人の版": {}, "勤怠の版": {}, "版": "",
           "読めない": [], "人の読めない": {}, "勤怠の読めない": {},
           "置き場": p, "台帳": {}, "マスタ": {}, "文脈": {}}
    月 = f"{支給年月[:4]}-{支給年月[4:]}"
    try:
        if 回 not in ("月", "賞与"):
            raise ValueError("月の回が月・賞与のどちらか未確認")
        マスタ = {t: 置.マスタを読む(口, p, t) for t in 型の口.マスタのタブたち()}
        if p.get("事務所"):
            マスタ["事務所"] = 置.タブを読む(口, p["事務所"], 型の口.管理表の役, "既定")
        out["マスタ"] = マスタ
        if not p.get("台帳"):
            raise ValueError("当年の台帳の登録が無い")
        会社 = p["会社"]
        # 出口の前の関所（月を回す）が止まりを集める時の人たちと同じ 1 つ（社員のタブのこの会社の全員・期間の外の人も入る）。
        out["社員の鍵"] = sorted(月次._氏名(マスタ, 会社)) if "社員" in マスタ else None
        年の格子, 年の行, 過去の解決 = {}, {}, {}
        def 年を読む(ym):
            年 = str(ym)[:4]
            if 年 in 年の行:
                return 年の行[年]
            id = (p.get("台帳") if 年 == 支給年月[:4] else
                  p.get(型の口.台帳の名(int(年))) or (p.get("前の年の台帳") if int(年) == int(支給年月[:4]) - 1 else None))
            if not id:
                raise ValueError(f"{年}年の参照する台帳の登録が無い")
            在る = 口.タブを並べる(id)
            役 = (("賞与の支給一覧", "その月だけの指示") if 回 == "賞与" else
                 ("読んだままの勤怠", "読んだままの勤怠の区間", "確定した勤怠", "確定した勤怠の区間",
                  "その月だけの指示", "締まった勤怠", "平均賃金の元"))
            要る = [t for t in 役 if 月次.台帳の形.在るタブの名(t, 在る) in 在る]
            赤, 知らせ = [], []
            grids = 出す._台帳を読む(口, id, 要る, 赤, 知らせ, "参照する年の台帳")
            if 赤:
                raise ValueError("／".join(赤))
            年の格子[年] = grids
            # 中の選択口は YYYY-MM を使う。表の並び・年月の表記揺れで意味を変えない。
            年の行[年] = {k: [{**a, "支給月": 月次.段.月(a["支給月"], "中")}
                             for a in _行(g) if 同じ会社か(str(a.get("会社", "")), 会社)] for k, g in grids.items()}
            return 年の行[年]
        全 = 年を読む(月)
        台帳 = 年の格子[支給年月[:4]]
        out["台帳"] = 台帳
        段へ = {**マスタ, **{k: v for k, v in 台帳.items() if k == "その月だけの指示"}}
        この月 = {k: [a for a in rows if _月(a.get("支給月")) == 支給年月] for k, rows in 全.items()}
        out["この月の台帳"] = この月
        始め = 終わり = None
        外, 文脈, b = {}, {}, {}
        if 回 == "賞与":
            if "賞与の支給一覧" not in 台帳:
                raise ValueError("賞与の対象を確定する支給一覧が無い")
            b = 月次.賞与の元を読む(台帳["賞与の支給一覧"], 会社, f"{月[:4]}.{月[5:]}支給")
            対象 = sorted({str(a.get("NO", "")) for a in b["支給一覧"]} - {""})
            out.update({"対象の鍵": 対象, "勤怠対象の鍵": [], "支給日": b["支給日"]})
            段のタブ, _ = 月次._タブと対応表(月次._台帳のタブを段へ(段へ))
            r = 月次.段.解く(月, **段のタブ)
        else:
            _, x, r, 段のタブ = 月次.入口の文脈を組む(月, 会社, 段へ, 置き場=None)
            文脈 = x["文脈"]
            期間の知らせ = []
            始め, 終わり, _, 仮 = 月次.繋.給与の期間(月, 会社, r, 期間の知らせ)
            if 仮 or 期間の知らせ:
                raise ValueError("給与の勤怠期間が未確認（入口の仮の期間を管理表へ確定で載せない）")
            out.update({"文脈": 文脈, "勤怠期間開始": str(始め), "勤怠期間終了": str(終わり)})
            来た = {str(a.get("NO", "")) for k in ("確定した勤怠", "その月だけの指示")
                    for a in この月.get(k, [])} - {""}
            来た |= {str(k[1]) for k in (r.get("入力") or {}) if 同じ会社か(str(k[0]), 会社)}
            その月, そろわない = 月次.段.その月の変動(月, 月次.段.行たち(段のタブ.get("月の変動", ())))
            来た |= {str(k[1]) for k in [*その月, *そろわない] if 同じ会社か(str(k[0]), 会社)}
            外 = 月次.繋.期間の外の人(会社, r, str(始め), str(終わり), 来た)
            対象 = sorted(str(k[1]) for k in r["決まり"] if 同じ会社か(str(k[0]), 会社) and str(k[1]) not in 外)
            勤怠不要 = set(map(str, 文脈.get("勤怠を取らない人") or ()))
            out.update({"対象の鍵": 対象, "勤怠対象の鍵": sorted(set(対象) - 勤怠不要), "対象から外した": 外})
        def 月を解く(前):
            if 前 not in 過去の解決:
                過去の解決[前] = 月次._その月を解く(会社, 段のタブ, None, 前)
            return 過去の解決[前]
        勤怠元たち, 給与元たち, 支給日たち = {}, {}, set()
        for no in 対象:
            規則 = _その人(r["決まり"], 会社, no)
            人 = _その人(r.get("人"), 会社, no)
            入力 = _その人(r.get("入力"), 会社, no)
            その人 = lambda k: [_意味の行(a) for a in この月.get(k, []) if str(a.get("NO", "")) in ("", no)]
            if 回 == "月" and no in out["勤怠対象の鍵"]:
                try:
                    線 = 法の線を引く(始め, 終わり)
                    勤怠 = {k: その人(k) for k in ("読んだままの勤怠", "読んだままの勤怠の区間", "確定した勤怠", "確定した勤怠の区間")}
                    境界 = _前の勤怠の元(会社, no, 月, 規則, 始め, 年を読む) if 勤怠["確定した勤怠"] else {}
                    日たち = [*勤怠["読んだままの勤怠"], *勤怠["確定した勤怠"], *境界.get("確定した勤怠", [])]
                    下 = min([始め, *(_日(x["日付"]) for x in 境界.get("確定した勤怠", []))])
                    勤怠元たち[no] = {"期間": [str(始め), str(終わり)],
                         "規則": _規則の意味(規則, 月, 下, 終わり, "勤怠", 日の型=_日別の型(日たち)), "文脈": _人の文脈(文脈, no, 始め, 終わり),
                         "法の線": {k: v for k, v in 線.items() if k != "出所"},
                         "勤怠": 勤怠, "前の境界": 境界,
                         "清算の前の月": _フレックスの元(会社, no, 月, 規則, 始め, 線, 年を読む, 月を解く) if その人("確定した勤怠") else []}
                except Exception as e:
                    out["勤怠の読めない"][no] = [f"勤怠の参照範囲が未確認: {type(e).__name__}: {e}"]
            try:
                if not 規則:
                    raise ValueError("対象者の当月の決まりが未確認")
                if 回 == "賞与":
                    日 = _日(b["支給日"])
                    元 = {"賞与": [_意味の行(a) for a in b["支給一覧"] if str(a.get("NO")) == no],
                         "賞与の引数": {k: _その人(v, 会社, no) for k, v in b["賞与の引数"].items()},
                         "規則": _規則の意味({**規則, **人}, 月, None, None, "賞与")}
                else:
                    日 = 暦.支給日(月, 規則["支払.支給日"], 規則["支払.支給日が休日"])
                    元 = {"規則": _規則の意味(規則, 月, 始め, 終わり, "給与"), "人": _規則の意味(_意味の行(人), 月, 始め, 終わり, "給与"),
                         "指示": その人("その月だけの指示"), "入力": _順序を残す(入力)}
                    if _平均賃金を参照する(規則, 人, 入力, その人("確定した勤怠")):
                        元["平均賃金の前の月"] = _平均賃金の元(会社, no, 月, 規則, 年を読む, 月を解く)
                支給日たち.add(str(日))
                元["支給日"] = str(日)
                元["法"] = _給与の法の元({**規則, **人}, 月, str(終わり or 日), str(日), 賞与=回 == "賞与", 始め=str(始め) if 始め else None)
                給与元たち[no] = 元
            except Exception as e:
                out["人の読めない"][no] = [f"給与の参照範囲が未確認: {type(e).__name__}: {e}"]
        # 月の残業の所定が別の人を参照する場合だけ、その人の同月の入力を結ぶ。
        from 芯.集計 import 会社の残業
        from 芯.集計.形 import 決まり as 集計の決まり
        for no, 元 in 勤怠元たち.items():
            基準 = 会社の残業.基準の人(集計の決まり(_その人(r["決まり"], 会社, no)))
            if 基準 and 基準 != no:
                if 基準 not in 勤怠元たち:
                    out["勤怠の読めない"][no] = ["月の所定の基準の人の勤怠を確認できない"]
                else:
                    元["基準の人"] = {"NO": 基準, "元": {k: v for k, v in 勤怠元たち[基準].items() if k != "基準の人"}}
            if no not in out["勤怠の読めない"]:
                out["勤怠の版"][no] = 指紋(元)
        for no in 対象:
            if no in out["勤怠対象の鍵"] and not out["勤怠の版"].get(no):
                out["人の読めない"].setdefault(no, []).extend(out["勤怠の読めない"].get(no, ["勤怠の参照範囲が未確認"]))
            if no in 給与元たち and no not in out["人の読めない"]:
                out["人の版"][no] = 指紋({**給与元たち[no], "勤怠": out["勤怠の版"].get(no, "勤怠不要")})
        if len(支給日たち) == 1:
            out["支給日"] = next(iter(支給日たち))
        if set(out["人の版"]) == set(対象):
            out["版"] = 指紋(out["人の版"])
        out["解いた"] = r   # 当月の確認範囲を使う人の判定にも、同じ段の解決を渡す。
        _成果物の指紋を組む(口, out, 会社, 月, 回, マスタ, r, 年を読む)
    except Exception as e:  # 読めない対象を 0 人で完了にしない。計算の門は元の口が照らす。
        out["読めない"].append(f"対象と入力の記録未確認: {type(e).__name__}: {e}")
    return out


def _管理の行(口, p, 名, 支給年月, 回=None):
    本 = p.get(型の口.Driveの名("管理表")) or p.get("事務所")
    格子 = 口.表を読む(本, drive口.範囲(表.Driveのタブ(名)))
    return [r for r in 表.行の辞書(名, 格子) if 同じ会社か(r.get("顧客ID"), p.get("顧客ID"))
            and _月(r.get("支給年月")) == 支給年月 and (回 is None or str(r.get("回", "")) == 回)]


def _数の根拠(対象, 完了, 単位, 根拠, **足す):
    return {"対象": len(対象) if 対象 is not None else None, "完了": len(完了), "単位": 単位,
            "対象の鍵": 対象, "完了の鍵": sorted(完了), "確認済み": 対象 is not None,
            "根拠": 根拠, **足す}


def 原本の置き場(口, p, ym):
    """月の既存の届いた物だけを引く。原本の無い月にフォルダを作らない。"""
    from drive口 import 置き場 as 置
    名 = 型の口.名("届いた物")
    if p.get(名):
        return p[名]
    月ごと = p.get(型の口.名("月ごと"))
    if not 月ごと:
        return None
    hits = [f for f in 口.子を並べる(月ごと) if
            (支給月の字.置き場の字を読む(f["name"]) or ())[:2] == (int(ym[:4]), int(ym[4:]))]
    if len(hits) > 1:
        raise ValueError("同じ支給月の置き場が複数ある")
    return 置.月の置き場(口, 月ごと, hits[0]["name"])[名] if hits else None


def 表の内容の指紋(表たち):
    """セルの位置・重複見出しを落とさず値だけを比べる。書式変更は含めない。"""
    # Sheetsは末尾の空セル・空行を返さない。保存前の格子も同じ形にする。
    grids = {}
    for n, g in 表たち.items():
        rows = [[str(v) if v is not None else "" for v in r] for r in g]
        for r in rows:
            while r and not r[-1]:
                r.pop()
        while rows and not rows[-1]:
            rows.pop()
        grids[n] = rows
    return hashlib.sha256(json.dumps(grids, ensure_ascii=False, sort_keys=True,
                                   separators=(",", ":")).encode()).hexdigest()


def 原本の指紋(口, f):
    """原本の内容を照合する。改名・整形だけのDrive版更新で読取を無効にしない。"""
    if f.get("mimeType") == "application/vnd.google-apps.spreadsheet":
        names = 口.タブを並べる(f["id"])
        grids = drive口.まとめて読む(口, f["id"], [drive口.範囲(n) for n in names])
        return 表の内容の指紋(dict(zip(names, grids)))
    return hashlib.sha256(口.ファイルを読む(f["id"])).hexdigest()


原本を持つ台帳 = ("読んだままの勤怠", "賞与の支給一覧", "その月だけの指示")


def _事務所の担当(p):
    if not p.get("会社の一覧の格子"):
        return "事務所の担当者（会社の担当未確認）"
    company = 表.会社の一覧を読む(p["会社の一覧の格子"]).get(str(p.get("顧客ID")), {})
    name = str(company.get("担当") or "").strip()
    return "事務所の担当者" + (f"（{name}）" if name else "（氏名未登録）")


def _台帳から原本の対象(raw, 保存, 入力):
    """台帳の行の 原本の名前 と 原本のリンク、書込みの根拠（取り込んだ原本の在り処）から、受け取った原本と
    その在り処を組む。在り処の無い名は受領の根拠にしない。勤怠の対象なのに読んだままの勤怠の行が無い人は欠けとして返す
    （原本の行が 0 件でも欠けを照らす。勤怠の対象の人を読めない月の欠けは None＝不明）。"""
    名 = {}
    for r in raw:
        n = str(r.get("原本の名前") or "").strip()
        if n and str(r.get("原本のリンク") or "").strip():
            名.setdefault(n, str(r["原本のリンク"]).strip())
    for n, f in 保存.items():
        if isinstance(f, dict) and f.get("根拠"):
            名.setdefault(str(n), str(f["根拠"]))
    if 入力.get("勤怠対象の鍵") is None or 入力.get("読めない"):
        return 名, None   # 勤怠の対象の人を読めない月は、行の無い人が居ないと言えない。欠けは不明（済みにしない）。
    勤怠の人 = {str(r.get("NO", "")) for r in 入力.get("この月の台帳", {}).get("読んだままの勤怠", [])}
    return 名, sorted(str(k) for k in 入力["勤怠対象の鍵"] if str(k) not in 勤怠の人)


def 原本を照らす(口, p, ym, 証拠, 入力):
    """必要な原本の評価、実在、読み取って保存した指紋を別々に照らす。"""
    out = deepcopy(証拠)
    工程 = out.setdefault("工程", {})
    raw = [a for k in 原本を持つ台帳 for a in 入力.get("この月の台帳", {}).get(k, [])]
    台帳の原本, 欠け = _台帳から原本の対象(raw, out.get("取り込んだ原本") or {}, 入力)
    out.pop("原本対象の根拠", None)   # 手の原本受領の記録（畳んだ口）の名残りは読まない。原本受領の正は台帳の行だけ。
    out.pop("原本不要の理由", None)
    if not 台帳の原本:
        out.pop("原本の対象", None)
        for 名 in ("原本受領", "原本読取・台帳取込"):
            工程[名] = {"対象": None, "確認済み": False,   # 前の写しの数・根拠・理由は持ち越さない（毎回 台帳から導く）
                "理由": ["台帳に原本の行（原本の名前・原本のリンク）が無い（届いたファイルだけでは全受領としない）"],
                "待ち": _事務所の担当(p) if 名 == "原本受領" else "給与担当（原本の読取り・台帳取込）"}
        return out
    必要 = [{"名": n} for n in sorted(台帳の原本)]
    proofs = [台帳の原本[n] for n in sorted(台帳の原本)]
    out["原本の対象"] = 必要
    親 = 原本の置き場(口, p, ym)
    files = 口.子を並べる(親) if 親 else []
    byname = {}
    for f in files:
        if f["name"] in byname:
            raise ValueError("同じ名の原本が複数ある")
        byname[f["name"]] = f
    names = [x["名"] for x in 必要]
    actual = set(names) & set(byname)
    工程["原本受領"] = _数の根拠(names, actual, "原本", proofs, 待ち=_事務所の担当(p))
    if 欠け is None:
        工程["原本受領"].update({"確認済み": False, "理由": ["今月の勤怠の対象の人を読めない（台帳に原本の行が無い人が居ないと言えない）"]})
    elif 欠け:
        工程["原本受領"].update({"確認済み": False, "理由": [f"台帳に原本の行が無い人が居る（未受領の原本を確認）: {', '.join(欠け)}"]})
    保存 = out.get("取り込んだ原本") or {}
    rowsources = {str(r.get("原本の名前", "")) for r in raw}
    complete, stale = set(), set()
    for name in actual:
        f = 保存.get(name)
        if not f:
            continue
        if f.get("版") != 原本の指紋(口, byname[name]):
            stale.add(name)
        elif name in rowsources and f.get("根拠"):
            complete.add(name)
    工程["原本読取・台帳取込"] = _数の根拠(names, complete, "原本",
        [f["根拠"] for f in 保存.values() if f.get("根拠")], 再処理=bool(stale), 有効数を確認済み=True,
        待ち="給与担当（原本の読取り・台帳取込）")
    if 欠け is None or 欠け:
        工程["原本読取・台帳取込"]["確認済み"] = False
    if names and not complete and not stale:
        工程["原本読取・台帳取込"]["理由"] = ["原本を読む前の内容指紋と、台帳へ保存した取込記録を確認する"]
    return out


def 原本取込が現在(証拠):
    """未受領・部分取込・旧版取込から『質問なし』を確定させない。"""
    for n in ("原本受領", "原本読取・台帳取込"):
        f = 証拠.get("工程", {}).get(n) or {}
        if (f.get("対象") is None or f.get("確認済み") is not True or
                f.get("完了") != f.get("対象") or f.get("再処理") or not f.get("根拠")):
            return False
        if f.get("対象") == 0 and not f.get("不要の理由"):
            return False
    return True


def 確認事項評価の版(証拠, 入力):
    if 入力.get("読めない") or 入力.get("人の読めない") or 入力.get("勤怠の読めない") or 入力.get("対象の鍵") is None:
        return ""
    return 指紋({"対象": 入力.get("対象の鍵"), "入力": 入力.get("人の版"),
        "原本": 証拠.get("原本の対象"), "取込": 証拠.get("取り込んだ原本")})


def 保存済みを照らす(証拠: dict, 入力: dict) -> dict:
    """保存した人の指紋を今と比べる。同じ入力の再取込・他人・未来の変更で全員を戻さない。"""
    out = deepcopy(証拠)
    工程 = out.setdefault("工程", {})
    for 名, 対象の列, 版の列 in (("勤怠集計・確定", "勤怠対象の鍵", "勤怠の版"),
                                ("給与計算", "対象の鍵", "人の版")):
        f = 工程.setdefault(名, {})
        対象 = 入力.get(対象の列)
        強制 = set(鍵たち(f.get("再処理の鍵")))
        前に済んだ = sorted(set(鍵たち(f.get("完了の鍵"))) | 強制)
        理由 = list(f.get("保存時の理由") or [])
        保存時 = (f.get("完了の人の版") if "完了の人の版" in f else f.get("人の版")) or {}
        今 = 入力.get(版の列) or {}
        不明 = 入力.get("勤怠の読めない" if 名 == "勤怠集計・確定" else "人の読めない") or {}
        合う = {n for n in 前に済んだ if n in (対象 or []) and n not in 強制 and n not in 不明
              and 保存時.get(n) and 保存時[n] == 今.get(n)}
        古い = {n for n in 前に済んだ if n in (対象 or []) and n not in 合う and n not in 不明}
        if 名 == "勤怠集計・確定":
            締め = {str(r.get("NO", "")): r for r in 入力.get("この月の台帳", {}).get("締まった勤怠", [])}
            開いた = {n for n in 合う if 締め.get(n, {}).get("締めの状態") != "締めた"}
            合う -= 開いた
            古い |= 開いた
        f.update(_数の根拠(対象, 合う, "人", f.get("根拠") or [],
                            版=指紋(今), 人の版=今, 完了の人の版=保存時, 再処理=bool(古い),
                            再処理の人=sorted(古い), 有効数を確認済み=True))
        f.pop("結果の版", None)  # 人ごとに照合した後、旧集約指紋で全員を失効させない。
        # 前の証拠は再開後も必要。完了の鍵には古い成功も残して再処理を失わない。
        f["完了の鍵"] = 前に済んだ
        f["理由"] = 理由
        if 対象 == []:
            f.update({"不要の理由": "対象者の適用範囲を確認し対象なし", "根拠": ["月の対象の解決"]})
        if 古い:
            f["理由"].append("保存後に入力が変わった人: " + "・".join(sorted(古い)))
        elif not 保存時 and 対象:
            f["確認済み"] = False
            f["理由"].append("現在の入力で保存された実行記録を未確認")
        if 不明:
            f["理由"].extend(f"{n}: 記録未確認（{'・'.join(xs)}）" for n, xs in 不明.items())
            f["確認済み"] = False
        if 入力.get("読めない"):
            f["理由"].extend(入力["読めない"])
            f.update({"対象": None, "確認済み": False, "完了": None, "再処理": False, "有効数を確認済み": False})
            f.pop("不要の理由", None)
    return out


def 実施行の指紋(工程, 行):
    columns = {
        "給与ソフト取込": ("今の版", "給与ソフト取込日時", "給与ソフト取込版", "給与ソフト取込根拠", "給与ソフト取込対象の鍵"),
        "最終納品": ("今の版", "納品日時", "納品版", "納品根拠", "納品目的", "納品先", "納品対象の鍵"),
        "確認事項の送付": ("確認ページ", "実送付日時", "実送付根拠", "実送付版", "実送付問いの鍵"),
    }
    return 指紋({k: 行.get(k) for k in columns[工程]})


def _明示の再処理を保つ(前, 今):
    """同じ実施記録を読み直しても明示失効は消さず、新しい実施のあった対象だけ解消する。"""
    markers = 前.get("再処理の実施") or {}
    hold = {k: v for k, v in markers.items() if not (今.get("実施の版") or {}).get(k)
            or 今["実施の版"][k] == v}
    if hold:
        今["再処理の実施"] = hold
        今["再処理の鍵"] = sorted(hold)
        今["再処理"] = True
        今["完了の鍵"] = sorted(set(今.get("完了の鍵") or []) - set(hold))
        今["完了"] = len(今["完了の鍵"])
        今["有効数を確認済み"] = True
        今["明示再処理の理由"] = list(前.get("明示再処理の理由") or [])
        今.setdefault("理由", []).extend(今["明示再処理の理由"])
    return 今


def 関連記録を読む(口, p, 支給年月: str, 回: str, 証拠: dict, 入力: dict | None = None) -> dict:
    """生成・実取込・最終納品を、保存された版とその対象ごとに確かめる。"""
    入力 = 入力 or {}
    out = deepcopy(証拠)
    工程 = out.setdefault("工程", {})
    出た = _管理の行(口, p, "出した物", 支給年月, 回)
    今の版 = {str(r["物"]): str(r.get("今の版", "")) for r in 出た if r.get("今の版") and r.get("リンク")}
    要る物 = sorted(set(鍵たち(入力.get("必要な成果物"))) | set(鍵たち(out.get("必要な成果物")))) or None
    if 要る物:
        out["必要な成果物"] = 要る物
    保存証 = out.get("成果物の根拠") or {}
    valid, stale, partial, unknown = set(), set(), set(), set()
    内訳 = []
    from 初期設定 import 型の口
    files = []
    for parent in set(p.get(型の口.名(n)) for n in ("出す物", "履歴")) - {None, ""}:
        files.extend(口.子を並べる(parent))
    for 物 in 要る物 or []:
        f = 保存証.get(物) or {}
        if not f and 物 not in 今の版:
            内訳.append(f"{物}: 未保存")
            continue
        if f.get("版") != 今の版.get(物):
            unknown.add(物)
            continue
        actual = [a for a in files if a["name"] == f.get("版") and 口.リンク(a["id"]) == f.get("根拠")]
        if not f.get("保存した内容の版"):
            unknown.add(物)
            continue
        if len(actual) != 1 or 原本の指紋(口, actual[0]) != f["保存した内容の版"]:
            stale.add(物)
            内訳.append(f"{物}: 保存した実物の内容を確認する")
            continue
        targets = (入力.get("成果物対象の鍵") or {}).get(物, f.get("必要対象の鍵"))
        people = set(鍵たち(f.get("対象の鍵")))
        current = (入力.get("成果物の人の版") or {}).get(物) or {}
        saved = f.get("成果物の人の版") or {}
        if targets is None or any(n not in current or n not in saved for n in people) or 入力.get("読めない"):
            unknown.add(物)
            continue
        changed = {n for n in people if saved[n] != current[n]}
        changed |= people & set(工程.get("給与計算", {}).get("再処理の人") or [])
        still = people - changed
        need = set(targets)
        内訳.append(f"{物}: {len(still & need)}/{len(need)}人")
        empty_changed = (not people and f.get("成果物の版") and
                         (入力.get("成果物の版") or {}).get(物) != f["成果物の版"])
        if changed or empty_changed:
            stale.add(物)
        elif need <= people and 物 in 今の版:
            valid.add(物)
        elif still:
            partial.add(物)
    proofs = [str(r["リンク"]) for r in 出た if r.get("リンク")]
    作成 = _数の根拠(要る物, valid, "種類", proofs, 再処理=bool(stale), 有効数を確認済み=True,
                       一部の根拠=sorted(partial), 理由=内訳)
    if unknown or 要る物 is None:
        作成["確認済み"] = False
        作成.setdefault("理由", []).append("必要な種類・対象または現在の入力との一致を未確認")
    作成["実施の版"] = {k: 指紋(v) for k, v in 保存証.items()}
    工程["成果物作成"] = _明示の再処理を保つ(工程.get("成果物作成", {}), 作成)
    ソフトの物 = [x for x in (要る物 or []) if x in ("取り込み", "賞与の取り込み")]
    for 名, 対象物, 日の列, 版の列, 根拠の列, 対象列 in (
        ("給与ソフト取込", ソフトの物, "給与ソフト取込日時", "給与ソフト取込版", "給与ソフト取込根拠", "給与ソフト取込対象の鍵"),
        ("最終納品", 要る物, "納品日時", "納品版", "納品根拠", "納品対象の鍵")):
        行たち = [r for r in 出た if r.get("物") in (対象物 or [])]
        実施した = {str(r["物"]) for r in 行たち if r.get(日の列) and r.get(根拠の列)
                  and r.get(版の列) == r.get("今の版")
                  and (名 != "最終納品" or (r.get("納品目的") == "最終納品" and r.get("納品先")))}
        完了, 一部, 対象不明, 実施内訳 = set(), set(), set(), []
        for r in 行たち:
            物 = str(r["物"])
            if 物 not in 実施した:
                continue
            need = (入力.get("成果物対象の鍵") or {}).get(物, (保存証.get(物) or {}).get("必要対象の鍵"))
            if not r.get(対象列) or need is None:
                対象不明.add(物)
                continue
            done = set(鍵たち(r[対象列])) & set(need)
            実施内訳.append(f"{物}: {len(done)}/{len(need)}人")
            if set(need) <= done and 物 in valid:
                完了.add(物)
            elif done and 物 in valid | partial:
                一部.add(物)
        過去 = any(r.get(版の列) and (r.get(版の列) != r.get("今の版") or r.get("物") in stale) for r in 行たち)
        前の実施 = 工程.get(名, {})
        工程[名] = _数の根拠(対象物, 完了, "種類", [str(r[根拠の列]) for r in 行たち if r.get(根拠の列)],
                                再処理=過去, 有効数を確認済み=True, 一部の根拠=sorted(一部), 理由=実施内訳)
        工程[名]["実施の版"] = {str(r["物"]): 実施行の指紋(名, r) for r in 行たち if r.get(根拠の列)}
        工程[名] = _明示の再処理を保つ(前の実施, 工程[名])
        if not 対象物:
            工程[名]["確認済み"] = False
        if set(対象物 or []) & unknown or 対象不明:
            工程[名]["確認済み"] = False
        if not 完了 and not 実施内訳:
            工程[名]["理由"].append("現在の版・対象の実施日時と根拠を確認する")
    対象 = None
    target_lists = [(入力.get("成果物対象の鍵") or {}).get(x, (保存証.get(x) or {}).get("必要対象の鍵")) for x in ソフトの物]
    if target_lists and all(isinstance(xs, list) for xs in target_lists):
        対象 = sorted(set().union(*(set(xs) for xs in target_lists)))
    if (ソフトの物 and 対象 == [] and not 入力.get("読めない")
            and not any((入力.get("成果物の読めない") or {}).get(x) for x in ソフトの物)):
        工程["給与ソフト取込"] = _数の根拠([], set(), "人", ["月の対象の解決と給与ソフト取込の設定"],
            不要の理由="当月の給与ソフト取込対象が0人と確認できた")
    return out


def _問いの送付記録(口, p):
    """過去に実送付した同じ問いも参照する。今月のページだけへ狭めない。"""
    from 出口 import 出す
    g = 出す._管理表を読む(口, p, "確認ページ")
    return [r for r in 表.行の辞書("確認ページ", g)
            if 同じ会社か(r.get("顧客ID"), p["顧客ID"])]


def 現在の確認ページ(頁):
    """URLごとに最後に登録した公開版を返す。同日の競合を版名の順で決めない。"""
    grouped = {}
    for r in 頁:
        url = r.get("確認ページ")
        if url:
            grouped.setdefault(url, []).append(r)
    out = {}
    for url, rows in grouped.items():
        dated = []
        for r in rows:
            try:
                day = 表.日(r["載せた日"], "載せた日") if r.get("載せた日") else (_月(r.get("支給年月")) + "00")
            except (ValueError, 表.拒む):
                day = ""
            dated.append((day, r))
        latest = max(day for day, _ in dated)
        current = [r for day, r in dated if day == latest]
        signatures = {指紋({k: r.get(k) for k in ("ページ版", "問いの鍵", "状況")}) for r in current}
        out[url] = current[0] if len(signatures) == 1 else None
    return out


def _反映の鍵(f, 範囲=None):
    """同じ問いの一部の人・期間だけを完了にするための参照キー。回答の値は写さない。"""
    return "|".join(str(getattr(f, k, "")) for k in ("鍵", "対象", "反映先", "何を", "効く月", "原本リンク")) + (
        "|" + 指紋(範囲) if 範囲 else "")


def _日の回答か(f, qa):
    return bool(f.原本リンク and qa.確定した勤怠の先か(f.反映先))


def _受領の版(t, f, qa):
    """原本参照が同じでも、受領本文・年度・訂正関係が変われば別の根拠にする。"""
    from 月次 import 答えの書き戻し as 書
    return 書.日の回答の受領版(t.答えたち, f)


def _日の反映証(t, f, 範囲, 実物, 月, qa):
    """正本が照らした対象日・区間の値を写さず、同じ列の指紋だけを保持する。"""
    from 芯.字 import 会社の照らし字
    from 月次 import 答えの書き戻し as 書, 勤怠の照らし as 照
    帳 = 書._台帳を型の名へ(((実物.get("会社") or {}).get(f.顧客ID) or {}).get("台帳")) or {}
    if not {"確定した勤怠", "確定した勤怠の区間"} <= set(帳):
        raise ValueError("日の回答を照らす日・区間の台帳が読めない")
    def 鍵(r):
        return (会社の照らし字(r.get("会社")), _月(r.get("支給月")), str(r.get("NO", "")).strip(), str(r.get("日付", "")).strip())
    日 = [r for r in 照.行に(帳["確定した勤怠"], "確定した勤怠")
          if _月(r.get("支給月")) == _月(f.効く月 or 月) and 書._確認範囲の日か(範囲, r, f.効く月 or 月)]
    日鍵 = {鍵(r) for r in 日}
    if not 日 or len(日鍵) != len(日):
        raise ValueError("日の回答の対象日を一意に読めない")
    区 = [r for r in 照.行に(帳["確定した勤怠の区間"], "確定した勤怠の区間") if 鍵(r) in 日鍵]
    def 値(r, 列):
        out = {c: str(r.get(c) if r.get(c) is not None else "").strip() for c in 列 if c not in 照.比べない列}
        out["会社"], out["支給月"] = 会社の照らし字(r.get("会社")), _月(r.get("支給月"))
        return out
    return {"版": 1, "顧客ID": 会社の照らし字(f.顧客ID), "支給年月": _月(月),
            "問いの鍵": f.鍵, "対象": f.対象, "原本リンク": qa.原本の参照(f.原本リンク),
            "確認範囲": [範囲], "受領の版": _受領の版(t, f, qa),
            "振り分けの版": 指紋({k: getattr(f, k) for k in ("対象", "反映先", "何を", "値", "効く月", "適用する確認範囲")}),
            "実物の版": 指紋({"日": [値(r, 照.日の列) for r in 日], "区間": [値(r, 照.区間の列) for r in 区]})}


_日の読戻しの用途 = "月の状態/日の回答の読戻し/v1"


def _日の証の字(v):
    return [json.dumps(v, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False)]


def _日の証が合う(保存, 今):
    from 初期設定 import _書く口の証 as 証
    if not isinstance(保存, dict) or not re.fullmatch(r"[0-9a-f]{32}", str(保存.get("確認ID", ""))):
        return False
    本文 = {k: v for k, v in 保存.items() if k != "読戻しの証"}
    return ({k: v for k, v in 本文.items() if k != "確認ID"} == 今
            and 証.合う([保存.get("読戻しの証")], _日の読戻しの用途, _日の証の字(本文)))


def 日の回答の根拠を組む(口, p, 支給年月, 期待, *, 確認ID=None):
    """実業務が返した期待勤怠を正本で読戻し、当該原本・範囲の小さい証拠を作る。"""
    from dataclasses import replace
    import uuid
    from 初期設定 import 質問と回答 as qa
    from 初期設定 import _書く口の証 as 証
    from 月次 import 答えの書き戻し as 書
    from 出口 import 出す
    月 = f"{支給年月[:4]}-{支給年月[4:]}"
    期待 = [x for x in 期待 if _月(x.get("効く月")) == 支給年月]
    if not 期待:
        return {}
    確認ID = 確認ID or uuid.uuid4().hex
    if not re.fullmatch(r"[0-9a-f]{32}", str(確認ID)):
        raise ValueError("日の回答の確認IDの形が合わない")
    if any(not 書.期待する勤怠の証が合う(x, p["顧客ID"], 月) for x in 期待):
        raise ValueError("正規に組んだ期待勤怠の証が合わない（同じ実行環境が返した未変更の値が必要）")
    赤 = []
    t = 出す._質問と回答を読む(口, p, 赤)
    if t is None or 赤:
        raise ValueError("日の回答の採用と受領原本を読めない")
    import 月次
    if 月次.答えの表の本か(t):
        raise ValueError("2 タブの答えの表では日の回答の根拠をここで組まない（締めが 確定した勤怠に日の答えを重ねる で 2_答え を直に読む）")
    採用 = qa.採用を解く(t, p["顧客ID"], 支給月=月)["採用"]
    fs, 各範囲 = [], {}
    for x in 期待:
        f = qa.振り分け(x["問いの鍵"], p["顧客ID"], x["対象"], x["反映先"], x["何を"], x["値"],
                      効く月=x["効く月"], 原本リンク=x["原本リンク"], 適用する確認範囲=x.get("適用する確認範囲", ""))
        if not _日の回答か(f, qa):
            raise ValueError("日の回答の期待値が確定勤怠を指していない")
        if _受領の版(t, f, qa) != x["受領の版"]:
            raise ValueError("期待勤怠を組んだ後に受領原文・年度・訂正関係が変わった")
        xs = [a["範囲"] for a in 採用 if a["問いの鍵"] == f.鍵
              and qa.原本の参照(a["原本リンク"]) == qa.原本の参照(f.原本リンク)
              and all(getattr(a["振り分け"], k) == getattr(f, k) for k in ("対象", "反映先", "何を", "値", "効く月"))]
        範囲 = qa.確認範囲を読む(x.get("確認範囲"))
        if not 範囲 or qa.確認範囲から引く(範囲, xs, 支給月=月):
            raise ValueError("日の回答の期待値が現在採用する原本・範囲と合わない")
        fs.append(f)
        各範囲[id(f)] = 範囲
    実物 = 実物を読む(口, p, fs, t.問いたち, 期待する勤怠=期待)
    out = {}
    for 行たち, 物 in 実物.values():
        for f in 行たち:
            if not qa.照らす(f, 物, 支給月=月):
                raise ValueError("日の回答の実物と業務処理の期待勤怠が合わない")
            for s in 各範囲[id(f)]:
                g = replace(f, 適用する確認範囲=qa.確認範囲の字([s]))
                v = {**_日の反映証(t, g, s, 物, 月, qa), "確認ID": 確認ID}
                v["読戻しの証"] = 証.出す(_日の読戻しの用途, _日の証の字(v))
                out[_反映の鍵(g, s)] = v
    if not out:
        raise ValueError("日の回答の読戻しの証拠が無い")
    return out


def 日の回答の根拠を照らす(口, p, 支給年月, 証拠):
    """応答欠落時の小さい証拠を、現在の採用原本・範囲・実物と読み合わせる。"""
    from dataclasses import replace
    from 初期設定 import 質問と回答 as qa
    from 出口 import 出す
    if not isinstance(証拠, dict) or not 証拠:
        raise ValueError("保存した日の回答の根拠が無い")
    月 = f"{支給年月[:4]}-{支給年月[4:]}"
    赤 = []
    t = 出す._質問と回答を読む(口, p, 赤)
    if t is None or 赤:
        raise ValueError("日の回答の現在の受領原本を読めない")
    import 月次
    if 月次.答えの表の本か(t):
        raise ValueError("2 タブの答えの表では日の回答の根拠をここで組まない（締めが 確定した勤怠に日の答えを重ねる で 2_答え を直に読む）")
    fs, 範囲 = [], {}
    for a in qa.採用を解く(t, p["顧客ID"], 支給月=月)["採用"]:
        f = replace(a["振り分け"], 顧客ID=p["顧客ID"], 適用する確認範囲=qa.確認範囲の字([a["範囲"]]))
        if _日の回答か(f, qa) and _反映の鍵(f, a["範囲"]) in 証拠:
            fs.append(f)
            範囲[id(f)] = a["範囲"]
    実物 = 実物を読む(口, p, fs, t.問いたち)
    見た = set()
    for 行たち, 物 in 実物.values():
        for f in 行たち:
            s = 範囲[id(f)]
            k = _反映の鍵(f, s)
            if not _日の証が合う(証拠[k], _日の反映証(t, f, s, 物, 月, qa)):
                raise ValueError("保存した日の回答の根拠が現在の受領原本・範囲・実物と一致しない")
            見た.add(k)
    if 見た != set(証拠):
        raise ValueError("保存した日の回答の原本・範囲が現在の採用に無い")
    return 証拠


def _今月に使う範囲(月次, s, 月, 入力):
    """その範囲の値を今月に読む人が居るか（居れば月の表の分母へ入れる）。

    人たちは出口の前の関所（月を回す）が止まりを集める時と同じ 社員の鍵 を渡す。関所が止める人と
    月の表が数える人を別の「今月の人」で決めない（期間の外の人に結んだ範囲も、関所が止めるなら数える）。
    社員のタブが無い時は関所と同じく None（人で絞らない）を渡す。
    """
    if not 月次.確認範囲は今月の扱いか(s, 月):
        return False
    return bool(月次.確認範囲を使う人(s, 人たち=入力.get("社員の鍵"), 解いた=入力.get("解いた"), 文脈=入力.get("文脈"),
                                  表A=入力.get("この月の台帳", {}).get("確定した勤怠", []),
                                  会社名=入力.get("置き場", {}).get("会社", "")))


def _現在の確認範囲(t, qa, 顧客ID, 月, qs, 止まり, 入力):
    """古い 3 タブの振り分けの行から今月の確認範囲を作る（2 タブの答えの表は 初期設定/答えの表.py が計算する）。
    旧行の範囲を本文から作らない。"""
    qmap = {q.鍵: q for q in qs}
    不明 = {x["問いの鍵"] for x in 止まり.get("誰にも結ばない問い", []) if x.get("問いの鍵") in qmap}
    開いた = {x["問いの鍵"] for k in ("止まり", "有給の止まり") for x in 止まり.get(k, [])
              if x.get("問いの鍵") in qmap}
    行 = []
    for f in t.振り分けたち:
        if not 同じ会社か(f.顧客ID, 顧客ID) or f.鍵 not in qmap or f.選択肢:
            continue
        月の字 = _月(f.効く月)
        if f.効く月 and not 月の字:
            不明.add(f.鍵)
            continue
        if 月の字 and 月の字 > 月.replace("-", ""):
            continue
        行.append({"問いの鍵": f.鍵, "振り分け": f})
    return 行, [], 開いた, 不明


def _答えの表の待ちと止まり(out, 本, p, 月, 入力):
    """質問と回答が答えの表（1_問い・2_答え の 2 タブ・docs/設計/答えの表.md）の時の数。

    答え待ちは `月次.開いている問いの数`、止まる人は `月次.止まる人たち`（問いの状態・仕事の列は読まない）。
    反映済みかの照らしと送付の記録はまだこの形で組んでいない＝済にせず、2 つの工程を確認済みでないで返す。"""
    import 月次
    工程 = out.setdefault("工程", {})
    待ち = 月次.開いている問いの数(本, p["顧客ID"], 月)
    止まる = 月次.止まる人たち(本, p["顧客ID"], 月, 人たち=入力.get("社員の鍵"))
    理由 = ["答えの表の反映済みかと送付の記録をこの月の根拠はまだ照らさない"]
    for 名 in ("確認事項の送付", "回答・設定反映"):
        工程[名] = {"対象": None, "確認済み": False, "理由": list(理由)}
    工程["回答・設定反映"].update({
        "答え待ち": 待ち, "止まる人": 止まる,
        "待ち": _事務所の担当(p) if 待ち else "給与担当（回答の確認・設定反映）"})
    return out


def 問いを読む(口, p, 支給年月, 証拠, 入力=None):
    """当月に効く確認範囲と反映先を照らす。受領・採用・実反映・実送付を混ぜない。

    継続する過去の回答は毎月再送させない。未分類の古い問いは記録未確認として
    残すが、この集約は個人の計算を止める門にはしない。空の質問表だけでは不要にしない。
    """
    import 月次
    from dataclasses import replace, asdict
    from 初期設定 import 質問と回答 as qa
    from 出口 import 出す
    out = deepcopy(証拠)
    工程 = out.setdefault("工程", {})
    if 入力 is None or 入力.get("対象の鍵") is None:
        # 今月の対象を読めない時、どの範囲を今月に使うかを決めない（分母を見当で作らない）。
        for 名 in ("確認事項の送付", "回答・設定反映"):
            工程[名] = {"対象": None, "確認済み": False, "理由": ["今月の対象の人を読めない"]}
        return out
    赤 = []
    t = 出す._質問と回答を読む(口, p, 赤)
    if t is None or 赤:
        for 名 in ("確認事項の送付", "回答・設定反映"):
            工程[名] = {"対象": None, "確認済み": False, "理由": 赤 or ["質問と回答を読めない"]}
        return out
    月 = f"{支給年月[:4]}-{支給年月[4:]}"
    if 月次.答えの表の本か(t):
        return _答えの表の待ちと止まり(out, t, p, 月, 入力)
    qs = []
    for q in t.問いたち:
        if not 同じ会社か(q.顧客ID, p["顧客ID"]) or q.状態 == qa.取り下げ:
            continue
        try:
            効く = qa.月に効く問いか(q, 月)
        except ValueError as e:
            赤.append(str(e))
            continue
        if 効く:
            qs.append(q)
    if 赤:
        for 名 in ("確認事項の送付", "回答・設定反映"):
            工程[名] = {"対象": None, "確認済み": False, "理由": 赤}
        return out
    qmap = {q.鍵: q for q in qs}
    文脈 = {"人たち": 入力.get("社員の鍵"), "解いた": 入力.get("解いた"), "文脈": 入力.get("文脈"),
            "表A": 入力.get("この月の台帳", {}).get("確定した勤怠", []),
            "表B": 入力.get("この月の台帳", {}).get("確定した勤怠の区間", []), "会社名": p.get("会社", "")}
    止まり = 月次.止まりを集める(t, p["顧客ID"], 月, **文脈)
    採用, 未解決, 開いた, 不明 = _現在の確認範囲(t, qa, p["顧客ID"], 月, qs, 止まり, 入力)
    対象, 合う, 問いの項目 = set(), set(), {}
    fs, 対応, 範囲たち, 実施の版 = [], {}, {}, {}
    日の証 = out.get("日の回答の反映根拠") or {}
    日の未確認, 日の失効 = [], []
    for a in 採用:
        # 実物の会社辞書は置き場のIDを鍵にする。正規照合で採用した行も同じ字へそろえる。
        f = replace(a["振り分け"], 顧客ID=p["顧客ID"])
        if a.get("範囲") and hasattr(f, "適用する確認範囲"):
            f = replace(f, 適用する確認範囲=qa.確認範囲の字([a["範囲"]]))
        k = _反映の鍵(f, a.get("範囲"))
        対象.add(k)
        問いの項目.setdefault(f.鍵, set()).add(k)
        対応[id(f)] = k
        範囲たち[id(f)] = a.get("範囲")
        if a.get("反映不要"):
            # 正本が受領原本と訂正関係を解いて確認済みとした回答。書込み先の無い確認に済印を要求しない。
            合う.add(k)
            実施の版[k] = 指紋([asdict(f), _受領の版(t, f, qa)])
        else:
            fs.append(f)
    if fs:
        実物 = 実物を読む(口, p, fs, qs)
        for 行たち, 物たち in 実物.values():
            for f in 行たち:
                # 済の印だけでも受領だけでも完了にしない。
                k, s = 対応[id(f)], 範囲たち[id(f)]
                if _日の回答か(f, qa):
                    前証 = 日の証.get(k)
                    if 前証 is None:
                        if f.反映済み:
                            日の未確認.append(f"問い {f.鍵}: 日の回答を実物と照らした保存根拠が未確認")
                        if any(x.get("問いの鍵") == f.鍵 and x.get("対象") == f.対象
                               and any(qa.確認範囲が重なる(a, s, 支給月=月) for a in x.get("確認範囲", []))
                               for x in 日の証.values()):
                            日の失効.append(f"問い {f.鍵}: 採用する原本・範囲が前の反映根拠と変わった")
                        continue
                    try:
                        一致 = _日の証が合う(前証, _日の反映証(t, f, s, 物たち, 月, qa))
                    except (ValueError, KeyError, TypeError) as ex:
                        日の未確認.append(f"問い {f.鍵}: 日の回答の実物が未確認（{ex}）")
                        continue
                    if not 一致:
                        日の失効.append(f"問い {f.鍵}: 受領原本・対象範囲・日または区間が変わったか、読戻しの証を確認できない")
                    if f.反映済み and 一致:
                        合う.add(k)
                        実施の版[k] = 指紋(前証)
                elif f.反映済み and qa.照らす(f, 物たち, 支給月=月):
                    合う.add(k)
                    実施の版[k] = 指紋(asdict(f))
    未解決の問い = set()
    for a in 未解決:
        qkey = a["問いの鍵"]
        未解決の問い.add(qkey)
        # 採用された値の反映待ちは、その項目の未完了で既に数えている。
        if a.get("適用待ち") and qkey in 問いの項目:
            continue
        k = qkey + "|未解決|" + 指紋(a.get("範囲") or {"訳": a.get("訳", "")})
        対象.add(k)
        問いの項目.setdefault(qkey, set()).add(k)
    for k in 開いた:
        if k not in 問いの項目:
            qkey = k + "|回答の確定"
            対象.add(qkey)
            問いの項目.setdefault(k, set()).add(qkey)
    # 古い回答済みの行でも当月への適用先が読めなければ、済と推測しない。
    for q in qs:
        if q.鍵 in 問いの項目 or q.鍵 in 不明 or q.状態 in qa.開いた状態:
            continue
        if not any(f.鍵 == q.鍵 for f in t.振り分けたち):
            if not _月(q.聞いた支給月) or _月(q.聞いた支給月) <= 支給年月:
                不明.add(q.鍵)
    qkeys = set(問いの項目)
    反映根拠 = ["質問と回答の当月の採用範囲と反映先の実物"] if qkeys else []
    前の反映 = 工程.get("回答・設定反映", {})
    工程["回答・設定反映"] = _数の根拠(sorted(対象) if 対象 else None, 合う, "項目", 反映根拠,
                                 再処理=bool(日の失効), 理由=[*日の失効, *日の未確認])
    if 日の未確認:
        工程["回答・設定反映"]["確認済み"] = False
    工程["回答・設定反映"]["実施の版"] = 実施の版
    工程["回答・設定反映"] = _明示の再処理を保つ(前の反映, 工程["回答・設定反映"])
    継続 = {k for k in qkeys if qmap[k].月ごと == "一度" and _月(qmap[k].聞いた支給月)
            and _月(qmap[k].聞いた支給月) < 支給年月 and qmap[k].状態 == qa.答えた
            and k not in 未解決の問い and 問いの項目[k] <= 合う}
    送付対象 = qkeys - 継続
    頁 = _問いの送付記録(口, p)
    今の頁 = 現在の確認ページ(頁)
    送った, 送付根拠, 旧版の送付, 送付不明, 実送付の版 = set(), [], set(), set(), {}
    for r in 頁:
        if not (r.get("実送付日時") and r.get("実送付根拠")):
            continue
        current = 今の頁.get(r.get("確認ページ"))
        candidates = set(鍵たち(r.get("実送付問いの鍵") or r.get("問いの鍵"))) & 送付対象
        for k in candidates:
            # 同じ問いでも今のページへ差し替わった場合、前のページの送付で済にしない。
            if qmap[k].リンク and r.get("確認ページ") != qmap[k].リンク:
                continue
            if not current or not current.get("ページ版") or not r.get("実送付版") or not r.get("実送付問いの鍵"):
                送付不明.add(k)
                continue
            if (current.get("状況") in ("差し替え", "取り下げ") or
                    r["実送付版"] != current["ページ版"] or k not in 鍵たち(current.get("問いの鍵"))):
                旧版の送付.add(k)
                continue
            送った.add(k)
            送付根拠.append(str(r["実送付根拠"]))
            実送付の版.setdefault(k, []).append(実施行の指紋("確認事項の送付", r))
    前の送付 = 工程.get("確認事項の送付", {})
    工程["確認事項の送付"] = _数の根拠(sorted(送付対象) if 送付対象 else None, 送った, "問", sorted(set(送付根拠)),
        再処理=bool(旧版の送付 - 送った), 有効数を確認済み=True)
    工程["確認事項の送付"]["実施の版"] = {k: 指紋(v) for k, v in 実送付の版.items()}
    工程["確認事項の送付"] = _明示の再処理を保つ(前の送付, 工程["確認事項の送付"])
    if 送付不明 - 送った:
        工程["確認事項の送付"].update({"確認済み": False, "理由": ["現在の公開版と実際に送った版・問いの記録を確認する"]})
    if 継続 and not 送付対象:
        工程["確認事項の送付"].update({"対象": 0, "確認済み": True,
            "不要の理由": "過去の一度だけの回答が当月にも有効で実物へ反映済み。追加送付は不要", "根拠": 反映根拠})
    if not qkeys and out.get("質問の評価済み") and out.get("質問評価が現在"):
        for 名 in ("確認事項の送付", "回答・設定反映"):
            工程[名] = {"対象": 0, "完了": 0, "単位": "問", "確認済み": True,
                        "不要の理由": "必要な原本と適用範囲を評価し、この月に必要な質問なし", "根拠": out["質問の評価済み"]}
    if 不明 or 止まり.get("形の崩れ"):
        理由 = ([f"適用先未確認の問い {len(不明)} 件: {'・'.join(sorted(不明))}"] if 不明 else []) + list(止まり.get("形の崩れ") or [])
        for 名 in ("確認事項の送付", "回答・設定反映"):
            工程[名].update({"対象": None, "確認済み": False, "理由": 理由})
    工程["確認事項の送付"]["待ち"] = "給与担当（確認事項の実送付）"
    # 答え待ち＝当月に効く答えの無い問い（まだ聞いていない・聞いている）。そのうち答えが来ても決まらなかった
    # （その他・分からない・相談します）問いは次の確認ページへ自動で載る（確認ページ._載せる問い）＝数で見せる。
    待ちの鍵 = sorted(k for k in qkeys if qmap[k].状態 in qa.開いた状態)
    答えの来た = {a.鍵 for a in t.答えたち if str(a.回答 or "").strip()}
    工程["回答・設定反映"]["答え待ち"] = len(待ちの鍵)
    工程["回答・設定反映"]["決まらない答え"] = sum(1 for k in 待ちの鍵 if k in 答えの来た)
    工程["回答・設定反映"]["待ち"] = (_事務所の担当(p) if 待ちの鍵 else "給与担当（回答の確認・設定反映）")
    return out


# --- 振り分けを反映先の実物と照らし、合った行だけ 済 にする -----------------------------------------------------------------
# どこまで書いたかの正本は 9 つの工程（`問いを読む` の 回答・設定反映）＝済の行を照らし直す写しは持たない。
# 呼ぶのは 月次/答えの書き戻しを当てる.py（書いた後の読戻し）と、日の回答の根拠（下の 実物を読む）だけ。

ここ = Path(__file__).resolve().parent


def _読み込む(名: str, path: Path):
    if 名 in sys.modules:
        return sys.modules[名]
    spec = importlib.util.spec_from_file_location(名, path)
    m = importlib.util.module_from_spec(spec)
    sys.modules[名] = m
    spec.loader.exec_module(m)
    return m


class _止める(Exception):
    """読む所で止めた（何も書いていない）。訳は人に見せる字。"""


def _読む(口, シートid: str, タブたち: list[str]) -> dict[str, list[list[str]]]:
    """同じシートのタブたちを 1 回で読む（無いタブは読まず返さない＝門は 実物が無い で合わないとする）。"""
    在る = set(口.タブを並べる(シートid))
    名たち = [t for t in dict.fromkeys(タブたち) if t in 在る]
    if not 名たち:
        return {}
    return dict(zip(名たち, drive口.まとめて読む(口, シートid, [drive口.範囲(t) for t in 名たち])))


def _型のタブ(シート役: str, 名: str) -> dict | None:
    return next((t for t in 型の口.シートの型(シート役)["タブ"] if 名 in (t["タブ"], t.get("名"))), None)


def _年(f, 問いたち: dict) -> str | None:
    q = 問いたち.get((f.鍵, _社字(f.顧客ID)))
    for 月 in (f.効く月, (q.聞いた支給月 if q else "")):
        月 = (月 or "").strip()
        if len(月) >= 7 and 月[:4].isdigit() and 月[4] in "-." and 月[5:7].isdigit():
            return 月[:4]
        if 月:
            return None  # 明示された効く月を、聞いた月に置き換えない
    return None


def 質問と回答を読む(口, 置き場: dict):
    """事務所の 質問と回答 の 3 タブを 1 回で読む → qa.表（訂正元を見ずに古い実物を済にしない）。
    置き場に無い・形が読めない時は _止める。"""
    from 初期設定 import 質問と回答 as qa
    名 = qa.ファイル()
    if not 置き場.get(名):
        raise _止める(f"置き場: 事務所の根 に {名} が無い")
    try:
        return qa.読む(_読む(口, 置き場[名], [qa.Driveのタブ(t) for t in ("問い", "答え", "振り分け")]))
    except ValueError as e:
        raise _止める(f"{名}: {e}") from e


def 実物を読む(口, 置き場: dict, 振り分けたち: list, 問いたち: list, *, 期待する勤怠=None) -> dict[str, tuple[list, dict]]:
    """振り分けたちの反映先が要る実物だけを Drive から読み、支給年ごとに分ける。
    → {支給年（決まらない行と台帳の要らない行は ""）: (その年の振り分けたち, 実物たち)}。
    実物たち は `質問と回答.照らす` の形 {"マスタ": {Driveのタブ名: 格子}, "会社": {顧客ID: {"台帳": {タブ: 格子}}}}
    に、門（`質問と回答.反映済みを照らして書く`）が照らす 読んだ証 を足した物（読んだ証を付けるのはここだけ＝手で組んだ実物では済を書けない）。
    読むのは反映先が要る物だけ: `マスタ/<タブ>` は門の側の `質問と回答.照らしに要るマスタのタブ`、`台帳/<タブ>` は
    台帳_<支給年>（支給年は行の 効く月、空なら問いの 聞いた支給月 の年・決まらない行は台帳を渡さない＝合わない）。
    同じシートは 1 回で読む。置き場に要る本が無い時は _止める。"""
    from 初期設定 import 質問と回答 as qa
    from 初期設定 import _書く口の証 as _証
    顧客ID = 置き場.get("顧客ID", "")
    問い = {(q.鍵, _社字(q.顧客ID)): q for q in 問いたち}
    マスタ = 型の口.名("マスタ")
    マスタのタブ: dict[str, list[str]] = {}   # 本の名 → Drive のタブの名
    年の行: dict[str, list] = {}
    台帳の必要: dict[str, list[str]] = {}

    for f in 振り分けたち:
        先 = qa.反映先の台帳.get((f.反映先 or "").strip(), (f.反映先 or "").strip())
        片 = 先.split("/")
        年 = ""
        if 要る := qa.照らしに要るマスタのタブ(f):   # 門が読むタブの正本は門の側（ここで写さない）
            for t in 要る:
                マスタのタブ.setdefault(型の口.タブの本(マスタ, t), []).append(型の口.タブの名(マスタ, t))
        elif 片[0] == "台帳" and len(片) >= 2:
            年 = _年(f, 問い) or ""   # 年の決まらない行は台帳を渡さない＝門は合わないとする
            型の = _型のタブ("台帳", "/".join(片[1:]).strip())
            if 年 and 型の is not None:
                ts = 台帳の必要.setdefault(年, [])
                ts.append(型の口.タブの名(型の口.名("台帳"), 型の["タブ"]))
                if 型の["タブ"] == "確定した勤怠" and f.原本リンク:
                    ts.append(型の口.タブの名(型の口.名("台帳"), "確定した勤怠の区間"))
        年の行.setdefault(年, []).append(f)

    実のマスタ: dict[str, list] = {}
    for 本, タブたち in マスタのタブ.items():
        if not 置き場.get(本):
            raise _止める(f"置き場: 事務所の根 に {本} が無い")
        実のマスタ.update(_読む(口, 置き場[本], タブたち))

    読んだ台帳 = {}
    for 年, タブたち in 台帳の必要.items():
        本 = 型の口.名("台帳").replace("<支給年>", 年)
        if not 置き場.get(本):
            raise _止める(f"置き場: 会社の置き場に {本} が無い")
        読んだ台帳[年] = _読む(口, 置き場[本], タブたち)
    out = {}
    for 年, 行たち in 年の行.items():
        台帳 = {tab: [list(row) for row in grid] for tab, grid in 読んだ台帳.get(年, {}).items()} if 年 else {}
        実物 = {"マスタ": 実のマスタ, "会社": {顧客ID: {"台帳": 台帳}}}
        if 期待する勤怠 is not None:
            実物["期待する勤怠"] = 期待する勤怠
        out[年] = (行たち, {**実物, qa.読んだ証: _証.出す(qa.実物の証の用途, qa.実物の字(実物))})   # 読んだ証を付けるのはここだけ
    return out


def 照らして当てる(口, 置き場: dict, 今日: str, *, 期待する勤怠=None, 確認範囲=None, 支給月="") -> tuple[int, dict]:
    """会社の置き場（drive口/置き場.会社の置き場 の戻り）の まだ済でない振り分けを実物と照らし、合った行だけ
    反映済み=済・反映した日 を `書く手順を当てる` で当てる（古い 3 タブだけ。2 タブの答えの表では何も書かず 0 を返す） → (code, {済にする, 合わない, 未解決, 当てた, 残りの手順, 赤})。
    合うかの正本は門 `質問と回答.反映済みを照らして書く`（ここで照らし方を写さない）。合わない行は書かない。
    済の行は照らし直さない（どこまで書いたかは 9 つの工程の 回答・設定反映 が実物から読み直す）。"""
    from dataclasses import replace
    from 初期設定 import 質問と回答 as qa
    from 出口.出す import 伏せる

    def 止める(赤):
        return 2, {"済にする": [], "合わない": [], "当てた": [], "残りの手順": [], "赤": 伏せる([赤])}

    try:
        _dt.date.fromisoformat(今日)
    except ValueError:
        return 止める(f"今日: {今日} が YYYY-MM-DD でない")
    顧客ID = 置き場.get("顧客ID", "")
    名 = qa.ファイル()
    if 置き場.get(名):
        try:
            在る = list(口.タブを並べる(置き場[名]))
        except drive口.上限:
            raise
        except Exception as e:  # noqa: BLE001
            return 止める(f"{名}: タブを読めない（{type(e).__name__}: {e}）")
        import 月次
        if 月次.答えの表の本か({t: [] for t in 在る}) and not any("振り分け" in t for t in 在る):
            # 2 タブの答えの表＝反映済みは 初期設定/答えの表.py が本から計算する（ここで書く列が無い）
            return 0, {"済にする": [], "合わない": [], "当てた": [], "残りの手順": [], "赤": [], "未解決": []}
    try:
        表 = 質問と回答を読む(口, 置き場)
        書戻し = _読み込む("月次_答えの書き戻し", ここ / "答えの書き戻し.py")
        def 選ぶ(t):
            if 支給月:
                return 書戻し.反映する行を選ぶ(t, 顧客ID, 支給月, 読戻し=True, 確認範囲=確認範囲)
            聞いた = {q.鍵: q.聞いた支給月 for q in t.問いたち if _社字(q.顧客ID) == _社字(顧客ID)}
            月たち = {書戻し.月の字(f.効く月 or 聞いた.get(f.鍵, "")) for f in t.振り分けたち
                    if _社字(f.顧客ID) == _社字(顧客ID) and not f.反映済み}
            out = {"振り分け": [], "未解決": []}
            for m in sorted(月たち or {""}):
                r = 書戻し.反映する行を選ぶ(t, 顧客ID, m, 読戻し=True, 確認範囲=確認範囲)
                for f in r["振り分け"]:
                    if 書戻し.月の字(f.効く月 or 聞いた.get(f.鍵, "")) == m and f not in out["振り分け"]:
                        out["振り分け"].append(f)
                for u in r["未解決"]:
                    if u not in out["未解決"]:
                        out["未解決"].append(u)
            return out
        選 = 選ぶ(表)
        開いた = [f for f in 選["振り分け"] if f.行 is not None]
        年ごと = 実物を読む(口, 置き場, 開いた, 表.問いたち, 期待する勤怠=期待する勤怠)
    except (_止める, drive口.上限, ValueError) as e:
        return 止める(str(e))

    手順: list[dict] = []
    済にする, 合わない = [], []
    for 行たち, 実物 in 年ごと.values():
        門 = qa.反映済みを照らして書く(表, 実物, 今日, 対象の振り分け=行たち, 支給月=支給月)
        for 先, 置く in (("済にする", 済にする), ("合わない", 合わない)):
            置く += [{"行": f.行, "鍵": f.鍵, "対象": f.対象, "反映先": f.反映先, "何を": f.何を} for f in 門[先]]
        手順 += 門["書く手順"]
    for xs in (済にする, 合わない):
        xs.sort(key=lambda x: x["行"])
    if not 手順:
        return 0, {"済にする": [], "合わない": 合わない, "当てた": [], "残りの手順": [], "赤": [], "未解決": 選["未解決"]}
    当てる口 = _読み込む("月次_書く手順を当てる", ここ / "書く手順を当てる.py")
    code, out = 当てる口.当てる(口, 置き場, {"書く手順": 手順,
        **({"期待する勤怠": 期待する勤怠} if 期待する勤怠 is not None else {})},
        **({"支給月": 支給月} if 期待する勤怠 is not None and 支給月 else {}))
    if code == 0 and not out.get("赤"):
        済行 = {x["行"] for x in 済にする}
        後 = replace(表, 振り分けたち=[replace(f, 反映済み=True, 反映した日=今日) if f.行 in 済行 else f for f in 表.振り分けたち])
        選 = 選ぶ(後)
    return code, {"済にする": 済にする, "合わない": 合わない, "未解決": 選["未解決"], **out}
