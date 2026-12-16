"""月の管理表を、保存された実物から読み直す。集計・給与計算・締めは呼ばない。

計算の対象と期間は既存の段の解決・入口の文脈から引く。状態を再現するために持つ物は
対象の鍵、意味のある入力の版、保存した証拠への参照だけ（金額の写しは持たない）。
原本の必要数・実送付・ソフト取込・最終納品は、実施した口の記録が無ければ推さない。
"""
from __future__ import annotations

import hashlib
import json
from copy import deepcopy

import drive口
from 初期設定 import 型の口
from 管理表 import 管理表 as 表
from 芯 import 支給月の字
from 芯.字 import 同じ会社か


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


def _行(格子) -> list[dict]:
    if not 格子:
        return []
    格子 = drive口.見出しの幅に揃える(格子)   # 読む格子の形の正本
    h = [str(c) for c in 格子[0]]
    return [{k: v for k, v in zip(h, r) if k} for r in 格子[1:] if any(str(c) for c in r)]


def 置き場をそろえる(口, 置き場: dict, 支給年月: str) -> dict:
    """会社の置き場でも月の置き場でも読む。無い月のフォルダを作らない。"""
    p = dict(置き場)
    p.setdefault("台帳", p.get(型の口.台帳の名(int(支給年月[:4]))))
    p.setdefault("事務所", p.get(型の口.Driveの名("管理表")))
    if 型の口.名("月ごと") in p or 型の口.名("決まり") in p:
        from 出口 import 出す
        月の置き場, _ = 出す.出す置き場へ(口, p, 支給月の字.そろえる(支給年月, "中"))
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


def _その人の固定月給(r, 会社, no, 値たち):
    """その人の固定月給の判定を 段の解決.解く の答え（r["固定月給の判定"]）から引く（判定し直さない）。"""
    from 芯.形 import 固定月給の判定を引く
    判定 = r["固定月給の判定"]
    鍵 = next((k for k in 判定 if isinstance(k, tuple) and len(k) >= 2 and 同じ会社か(str(k[0]), 会社) and str(k[1]) == no),
              (会社, no))
    return 固定月給の判定を引く(判定, 鍵, 値たち)


def _日(v):
    from 芯.形 import 日付にそろえる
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
    from 芯.形 import 区分か, 給与の部品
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
            規則.get("日割.入退社") not in (None, "", "しない", "時間割り", "変形の総枠で時間割り")):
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
    前月 = 支給月の字.ずらす(月, -1)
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
    from 芯.集計.月 import 期間の日付, 期間の値
    起, 末 = 期間の日付(期間の値(規則.get, "時間.清算期間"))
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
        前 = 支給月の字.ずらす(前, -1)
        決, 前線, _, a, b = 月を解く(前)
        if b < 起:
            break
        if not (起 <= a <= b < 始め):
            continue
        d = _その人(決, 会社, no)
        if not d or not 月次._フレックスの長い清算か((会社, no), d, 会社):
            raise ValueError(f"{前}: フレックスの当時の決まりを確定できない")
        台 = 年を読む(前)
        rows = {k: [_意味の行(x) for x in 台.get(k, []) if str(x.get("NO", "")) == no and 支給月の字.同じ月か(x.get("支給月"), 前)]
                for k in ("確定した勤怠", "確定した勤怠の区間", "締まった勤怠")}
        if not rows["確定した勤怠"] or not any(x.get("締めの状態") == "締めた" for x in rows["締まった勤怠"]):
            raise ValueError(f"{前}: 清算に必要な確定した勤怠か締まった勤怠（7_締めた勤怠（月））の 締めた の印が無い")
        境界 = _前の勤怠の元(会社, no, 前, d, a, 年を読む)
        日たち = [*rows["確定した勤怠"], *境界.get("確定した勤怠", [])]
        下 = min([a, *(_日(x["日付"]) for x in 境界.get("確定した勤怠", []))])
        out.append({"支給月": 前, "規則": _規則の意味(d, 前, 下, b, "勤怠", 日の型=_日別の型(日たち)), "台帳": rows,
                    "法の線": {k: v for k, v in 前線.items() if k != "出所"},
                    "前の境界": 境界})
    return out


def _平均賃金を参照する(規則, 人, 入力, 日の行, 固定):
    """日額の明答はそこで終える。休業・年休の実在、部品の単価の元を読む。`固定` はその人の固定月給の判定（段の解決.解く の答え）。"""
    if "平均賃金.日額" in 入力:
        return False
    if 固定 is True:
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
        前 = 支給月の字.ずらす(前, -1)
        台 = 年を読む(前)
        if "平均賃金の元" not in 台:
            raise ValueError(f"{前}: 平均賃金の元のタブが未確認")
        rows = [x for x in 台["平均賃金の元"] if str(x.get("NO", "")) == no and 支給月の字.同じ月か(x.get("支給月"), 前)]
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
        締め = [x for x in 台.get("締まった勤怠", []) if str(x.get("NO", "")) == no and 支給月の字.同じ月か(x.get("支給月"), 前)]
        if row.get("記録の元") == "計算" and not any(x.get("締めの状態") == "締めた" for x in 締め):
            raise ValueError(f"{前}: 平均賃金の元を保存した月の締めが未確認")
        out.append({"支給月": 前, "元": _意味の行(row),
                    "締め": [_意味の行(x) for x in 締め] if row.get("記録の元") == "計算" else []})
    return out


def _給与の法の元(規則, 月, 終わり, 支給日, *, 賞与=False, 始め=None):
    """式を回さず、該当日・該当する保険/部品の表だけを正本から引く。"""
    from 芯 import 引く口, 法の線の読み方
    from 芯.形 import 給与の部品, 区分か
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
        y, m = 支給月の字.読む(月)
        ym = (y, m) if 賞与 else 保険料の月(y, m, 規則.get("社保.徴収の月"))
        基準 = 支給月の字.字にする(*ym, "中")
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
        from 芯 import 暦
        from 芯.計算.支給控除 import 皆勤の数え方, 皆勤の線
        for 名 in ("時間.暦", "時間.会社の暦"):
            v = 規則.get(名)
            if (not isinstance(v, dict) or "シフト" in v or
                    v.get("祝日") != 暦.祝日の扱い[0] or   # 祝日 の鍵の無い暦は既定の 休み で埋めない（暦を読む が形の外にして計算が止まる）
                    (名 == "時間.会社の暦" and ((皆勤の数え方.get(str(規則.get(皆勤の線) or "").strip()) or {}).get("届く") or {}).get("相手")
                     != "会社の暦の所定日数")):
                continue
            a, b = _暦の参照期間(規則, _日(始め), _日(終わり), "給与", 名)
            # 日数・給与を数えず、実際の暦の範囲に入る祝日だけを読む。
            祝 = set().union(*(暦.祝日(y)[0] for y in range(a.year, b.year + 1)))
            out[名 + "の祝日"] = {"期間": [str(a), str(b)], "日": sorted(str(x) for x in 祝 if a <= x <= b)}
    return out


def _外れの訳(e: Exception) -> str:
    """成果物の読めない に積む訳。選べる値の外（段の解決.読めないセル の 返り）は返りの 1 文（名・値・選べる値・次）を
    そのまま積む＝LLM が当て直せる。ほかは例外の種だけ（中の訳に顧客の値が混ざり得るので積まない）。"""
    返り = getattr(e, "返り", None)
    return str(返り) if 返り is not None else type(e).__name__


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
    止める人 = {str(a.get("NO")) for a in y.get("止める物", [])}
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
            if no in 止める人:
                raise ValueError("有給の入力に未確認の値がある")
            入 = _日(p.get("入社日"))
            残高日 = _日(p["有給の始めの日"]) if p.get("有給の始めの日") else None
            基準日, 外れ = 有給.付与の基準日(会社値)
            if 外れ:
                raise ValueError(外れ)
            揃える, 初回は法の日 = 基準日
            揃 = 会社値.get("有給.揃えた日") if 揃える else None
            if 揃 and not 有給.揃えた日の形か(揃):
                raise ValueError("有給を揃える日が未確認")
            grants = 有給.付与の日たち(入, 基準, 揃, 法, 初回は法の日)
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
            次 = 有給.付与の日たち(入, 有給.月を足す(基準, 13), 揃, 法, 初回は法の日)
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


def _成果物の対象を組む(口, out, 会社, 月, 回, マスタ, r, 年を読む):
    """成果物ごとの対象と、形・対応・有給の参照が読めない人を記録する（人ごとの指紋は作らない）。"""
    import 月次
    from dataclasses import asdict
    from 出口 import 形
    from 初期設定 import 対応表 as 対応の口
    対象, p = out["対象の鍵"], out["置き場"]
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
    out["成果物の読めない"] = {}
    # 標準の 出す._出口を組む は明細を構成しない。直呼びの任意の出口.明細を推測しない。
    out["成果物の読めない"]["明細"] = {"*": ["任意の明細の出力設定（実行時の出口.明細）が未確認"]}
    作る元 = {}
    try:
        書き方 = 月次._時間の書き方(月次._その会社(r["決まり"], 会社))
        for 物 in ("支給控除一覧_雇用", "支給控除一覧_業務委託"):
            作る元[物] = {"時間の書き方": 書き方}
    except Exception as e:
        for 物 in ("支給控除一覧_雇用", "支給控除一覧_業務委託"):
            out["成果物の読めない"][物] = {no: [f"出力形式が未確認: {_外れの訳(e)}"] for no in 物の対象[物]}
    try:
        d = 形.形をmdから読む(口.字を読む(p["事務所のルール"]), (会社, p["顧客ID"]), p.get("会社の一覧"))
        型 = 形.形を組む(d)
        対応 = 月次.台帳の形.外した行を除く(マスタ.get("対応表") or [])
        対応の口.読む(対応, 会社)   # 対応が読めない時は取り込みの対象を読めないにする
        外 = set(形.渡さない人を組む(会社, 対応))
        if 型.委託も取り込む is not True:   # 無い（未確認）時は月次がその委託の人だけ止める＝取り込みに載らない（月は落とさない）
            外 |= 委託
        物 = "賞与の取り込み" if 回 == "賞与" else "取り込み"
        物の対象[物] = sorted(set(対象) - 外)
        欄 = 形.欄の対応を組む(会社, 月次.台帳の形.外した行を除く(月次.段.行たち(マスタ.get("支給控除の項目", ()))),
                            対応, 支給月=月)
        作る元[物] = {"形": _順序を残す(asdict(型)), "欄": _順序を残す(欄),
                       "時間の書き方": 月次._時間の書き方(月次._その会社(r["決まり"], 会社))}
    except Exception as e:
        物 = "賞与の取り込み" if 回 == "賞与" else "取り込み"
        out["成果物の読めない"][物] = {no: [f"取り込みの形・対応が未確認: {_外れの訳(e)}"] for no in 対象}
    for 物 in 作る元:
        for no in 物の対象[物]:
            if no in out["人の読めない"]:
                out["成果物の読めない"].setdefault(物, {})[no] = ["給与の現在の入力を確認できない"]
    if 回 == "賞与":
        return
    物 = "有給休暇管理表"
    try:
        ids, 元, 読めない = _有給の成果物の元(会社, 月, r, マスタ, 年を読む)
        物の対象[物] = ids
        out["成果物の読めない"][物] = {**読めない, **{no: ["有給の参照範囲が未確認"] for no in ids if no not in 元 and no not in 読めない}}
    except Exception as e:
        out["成果物の読めない"][物] = {"*": [f"有給の対象・期間が未確認: {type(e).__name__}: {e}"]}


def 入力を読む(口, 置き場: dict, 支給年月: str, 回: str) -> dict:
    """計算を回さず、その月に効く対象・入力・過去の依存だけを読む。

    読めない人の指紋は作らず、その人の理由を別に返す。未知を空・0で指紋化しない。
    賞与は支給一覧が分母で、給与の締め日・勤怠期間・年の有給台帳を必要としない。
    """
    import 月次
    from 出口 import 出す
    from 芯 import 暦
    from 芯.集計.法の線の橋 import 法の線を引く
    p = 置き場をそろえる(口, 置き場, 支給年月)
    out = {"対象の鍵": None, "勤怠対象の鍵": None, "版": "",
           "読めない": [], "人の読めない": {}, "勤怠の読めない": {},
           "置き場": p, "台帳": {}, "マスタ": {}, "文脈": {}}
    月 = 支給月の字.そろえる(支給年月, "中")
    try:
        if 回 not in ("月", "賞与"):
            raise ValueError("月の回が月・賞与のどちらか未確認")
        赤: list[str] = []
        マスタ = 出す.マスタのタブを読む(口, p, 赤)   # 月を回す と同じ 1 本（同じタブを読む＝根拠と計算の元がずれない）
        if 赤:
            raise ValueError("／".join(赤))
        out["マスタ"] = マスタ
        if not p.get("台帳"):
            raise ValueError("当年の台帳の登録が無い")
        会社 = p["会社"]
        # 出口の前の関所（月を回す）が止める人を見る時の人たちと同じ 1 つ（社員のタブのこの会社の全員・期間の外の人も入る）。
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
                             for a in _行(g) if 同じ会社か(str(a.get("会社", "")), 会社)
                             and not 月次.台帳の形.外したか(a)] for k, g in grids.items()}
            return 年の行[年]
        全 = 年を読む(月)
        台帳 = 年の格子[支給年月[:4]]
        out["台帳"] = 台帳
        段へ = {**マスタ, **{k: v for k, v in 台帳.items() if k == "その月だけの指示"}}
        この月 = {k: [a for a in rows if 支給月の字.同じ月か(a.get("支給月"), 支給年月)] for k, rows in 全.items()}
        out["この月の台帳"] = この月
        始め = 終わり = None
        外, 文脈, b = {}, {}, {}
        if 回 == "賞与":
            if "賞与の支給一覧" not in 台帳:
                raise ValueError("賞与の対象を確定する支給一覧が無い")
            b = 月次.賞与の元を読む(台帳["賞与の支給一覧"], 会社, 月)
            対象 = sorted({str(a.get("NO", "")) for a in b["支給一覧"]} - {""})
            out.update({"対象の鍵": 対象, "勤怠対象の鍵": [], "支給日": b["支給日"]})
            段のタブ, _ = 月次._タブと対応表(月次._台帳のタブを段へ(段へ))
            r = 月次.段.解く(月, **段のタブ)
        else:
            _, x, r, 段のタブ = 月次.入口の文脈を組む(月, 会社, 段へ, 置き場=None)
            文脈 = x["文脈"]
            期間の知らせ = []
            始め, 終わり, _, 未確認 = 月次.繋.給与の期間(月, 会社, r, 期間の知らせ)
            if 未確認 or 期間の知らせ:
                raise ValueError("給与の勤怠期間が未確認（入口の確かめていない期間を管理表へ確定で載せない）")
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
                    if _平均賃金を参照する(規則, 人, 入力, その人("確定した勤怠"),
                                         _その人の固定月給(r, 会社, no, {**規則, **人})):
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
        読めた = {}
        for no in 対象:
            if no in out["勤怠対象の鍵"] and (no not in 勤怠元たち or no in out["勤怠の読めない"]):
                out["人の読めない"].setdefault(no, []).extend(out["勤怠の読めない"].get(no, ["勤怠の参照範囲が未確認"]))
            if no in 給与元たち and no not in out["人の読めない"]:
                読めた[no] = {**給与元たち[no], "勤怠": 勤怠元たち.get(no, "勤怠不要")}
        if len(支給日たち) == 1:
            out["支給日"] = next(iter(支給日たち))
        # 月の状態の工程（給与計算・成果物作成）の「版」に持つ全体の版。全員読めた時だけ作り、人ごとの版は持たない。
        if set(読めた) == set(対象):
            out["版"] = 指紋(読めた)
        out["解いた"] = r   # 解いた段を返す。
        _成果物の対象を組む(口, out, 会社, 月, 回, マスタ, r, 年を読む)
    except Exception as e:  # 読めない対象を 0 人で完了にしない。計算の門は元の口が照らす。
        out["読めない"].append(f"対象と入力の記録未確認: {type(e).__name__}: {e}")
    return out


def _管理の行(口, p, 名, 支給年月, 回=None):
    本 = p.get(型の口.Driveの名("管理表")) or p.get("事務所")
    格子 = 口.表を読む(本, drive口.範囲(表.Driveのタブ(名)))
    return [r for r in 表.行の辞書(名, 格子) if 同じ会社か(r.get("顧客ID"), p.get("顧客ID"))
            and 支給月の字.同じ月か(r.get("支給年月"), 支給年月) and (回 is None or str(r.get("回", "")) == 回)]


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


def 済んだ人を今の対象に当てる(証拠: dict, 入力: dict) -> dict:
    """保存した完了の人を今の対象に当てる。済の記録は書いた口がその場で残すので、版の照らし直しはしない。"""
    out = deepcopy(証拠)
    工程 = out.setdefault("工程", {})
    for 名, 対象の列 in (("勤怠集計・確定", "勤怠対象の鍵"), ("給与計算", "対象の鍵")):
        f = 工程.setdefault(名, {})
        対象 = 入力.get(対象の列)
        強制 = set(鍵たち(f.get("再処理の鍵")))
        前に済んだ = sorted(set(鍵たち(f.get("完了の鍵"))) | 強制)
        理由 = list(f.get("保存時の理由") or [])
        不明 = 入力.get("勤怠の読めない" if 名 == "勤怠集計・確定" else "人の読めない") or {}
        合う = {n for n in 前に済んだ if n in (対象 or []) and n not in 強制 and n not in 不明}
        古い = {n for n in 前に済んだ if n in (対象 or []) and n not in 合う and n not in 不明}
        if 名 == "勤怠集計・確定":
            締め = {str(r.get("NO", "")): r for r in 入力.get("この月の台帳", {}).get("締まった勤怠", [])}
            開いた = {n for n in 合う if 締め.get(n, {}).get("締めの状態") != "締めた"}
            合う -= 開いた
            古い |= 開いた
        f.update(_数の根拠(対象, 合う, "人", f.get("根拠") or [],
                            再処理=bool(古い), 再処理の人=sorted(古い), 有効数を確認済み=True))
        f.pop("結果の版", None)
        # 前の証拠は再開後も必要。完了の鍵には古い成功も残して再処理を失わない。
        f["完了の鍵"] = 前に済んだ
        f["理由"] = 理由
        if 対象 == []:
            f.update({"不要の理由": "対象者の適用範囲を確認し対象なし", "根拠": ["月の対象の解決"]})
        if 古い:
            f["理由"].append("やり直しが要る人: " + "・".join(sorted(古い)))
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
        読めない = (入力.get("成果物の読めない") or {}).get(物) or {}
        if (targets is None or 入力.get("読めない") or (people and "*" in 読めない)
                or any(n in 読めない for n in people)):
            unknown.add(物)
            continue
        changed = people & set(工程.get("給与計算", {}).get("再処理の人") or [])
        still = people - changed
        need = set(targets)
        内訳.append(f"{物}: {len(still & need)}/{len(need)}人")
        if changed:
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
                day = 表.日(r["載せた日"], "載せた日") if r.get("載せた日") else ((支給月の字.そろえる(r.get("支給年月"), "年月") or "") + "00")
            except (ValueError, 表.拒む):
                day = ""
            dated.append((day, r))
        latest = max(day for day, _ in dated)
        current = [r for day, r in dated if day == latest]
        signatures = {指紋({k: r.get(k) for k in ("ページ版", "問いの鍵", "状況")}) for r in current}
        out[url] = current[0] if len(signatures) == 1 else None
    return out


def 問いを読む(口, p, 支給年月, 証拠, 入力=None):
    """確認事項の送付・回答・設定反映 の 2 工程（表示だけ・月は止めない）。
    送付: 今月の確認ページ（URL ごとの今の版・差し替え・取り下げを除く）に載せた問いの鍵を、実際に送った問いの鍵と照らす。
    回答・設定反映: 開いた問いは止まった人で決まる（答えたかは 11_調べの記録 でなく、マスタ・確定した勤怠に値が入り回し直して止まらない事）
    ＝給与計算の欄の済んだ人をそのまま数える。止まる人が 0 なら完了。"""
    out = deepcopy(証拠)
    工程 = out.setdefault("工程", {})
    if 入力 is None or 入力.get("対象の鍵") is None:
        # 今月の対象を読めない時、どの範囲を今月に使うかを決めない（分母を見当で作らない）。
        for 名 in ("確認事項の送付", "回答・設定反映"):
            工程[名] = {"対象": None, "確認済み": False, "理由": ["今月の対象の人を読めない"]}
        return out
    計算 = 工程.get("給与計算") or {}
    # 止まった人は給与計算が書いた物だけで数える（勤怠集計が今の対象を当てただけの欄で決めない）。
    if not 計算.get("保存済み") or 計算.get("対象") is None or 計算.get("確認済み") is not True:
        for 名 in ("確認事項の送付", "回答・設定反映"):
            工程[名] = {"対象": None, "確認済み": False, "理由": ["給与計算をまだ回していない（止まる人が分からない）"]}
        return out
    工程["回答・設定反映"] = {k: deepcopy(計算.get(k)) for k in ("対象", "完了", "対象の鍵", "完了の鍵", "確認済み", "根拠", "再処理", "不要の理由") if k in 計算}
    工程["回答・設定反映"]["単位"] = "人"
    if 計算["完了"] < 計算["対象"]:
        工程["回答・設定反映"]["理由"] = ["止まった人が居る（問いの答えをマスタ・確定した勤怠へ書き、回し直す）"]
    月 = 支給月の字.そろえる(支給年月, "年月")
    頁 = 現在の確認ページ([r for r in _問いの送付記録(口, p) if 支給月の字.そろえる(r.get("支給年月"), "年月") == 月])
    if None in 頁.values():
        工程["確認事項の送付"] = {"対象": None, "確認済み": False, "理由": ["同じ日に違う版の確認ページの行が在る（どれが今の版か決めない）"]}
        return out
    今 = [r for r in 頁.values() if r.get("状況") not in ("差し替え", "取り下げ")]
    要る = {k for r in 今 for k in 鍵たち(r.get("問いの鍵"))}
    送った = {k for r in 今 if r.get("実送付版") and r.get("実送付版") == r.get("ページ版")
              for k in 鍵たち(r.get("実送付問いの鍵"))} & 要る
    根拠 = sorted({r["実送付根拠"] for r in 今 if r.get("実送付根拠")}) or ["確認ページ"]
    if not 要る and 工程["回答・設定反映"].get("理由"):
        工程["確認事項の送付"] = {"対象": None, "確認済み": False,
                                "理由": ["止まった人が居るのに今月の確認ページに載せた問いが無い（問いを作って送る）"]}
        return out
    工程["確認事項の送付"] = _数の根拠(sorted(要る), 送った, "問", 根拠,
        **({"不要の理由": "今月の確認ページに載せた問いが無く、止まった人も居ない"} if not 要る else {}))
    return out
