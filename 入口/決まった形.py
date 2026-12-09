"""入口の 1 本: AI が原本（PDF・画像〔jpeg など〕・Excel・CSV・メール・メモ…）を読んで **決まった形** に直した物を受け、形を照らして
表 A・B（と手当・控除の行）にする。拡張子・様式・製品で道を分けない（どの原本も同じ道）。原本の字を読むのは AI、ここは結果を見るだけ。

決まった形（値）:
  {"人": [{"勤怠の表記", "原本の名前"?, "日": [日の行], "読み2"?: [日の行], "メモ"?: [字], "月のメモ"?: {語: 数}}],
   "手当控除": [{"勤怠の表記" か "NO", "項目", "額" か "個数", "単価"?, "適用開始"?, "原本の名前"?}]}
日の行:
  {"日付", "出退"?: [{"出", "退", "出所"?, "出の出所"?, "退の出所"?}], "外出"?: [{"外出", "戻", "出所"?, "外出の出所"?, "戻の出所"?}],
   "休憩"?（長さ H:MM）, "区分"?, "書き足した残業"?（長さ H:MM）,
   "印"?: [印], "備考"?, "原本の時間"?: {語: 分か H:MM}, "振替の相手の日"?, "代休の相手の日"?, "曖昧"?, "原本の場所"?,
   "要確認"?: [AI が原本を見て確かめが要ると書いた理由]}
時刻は H:MM（日またぎは退が出より前のまま書く）。出所 は組の両方・<欄>の出所 はその欄だけ（片方だけ手書き）。出所は 口.時刻の出所たち、印は 口.印たち の語。
形に無い鍵・読めない時刻・語の外の出所や印はその日の要確認（黙って捨てない・推さない）。

照らす 5 点と照らす関数（入口の照らしはこの file に置く。口は材料を組み、ここを呼ぶ）:
  空      形の検査（区間の始め・休暇の単位と時間・代休の相手の日・勤務の日の労働）／_日（日付）／_手当控除（適用の月・個数・単価）
          ※ 区分と所定を引いて決める空（勤務日に時刻も区分も無い・振替の相手の日が無い）は文脈の要る 口._一日
  形      形の検査（表 A・B・日の種類）／_日（日の鍵・人の鍵・時刻の組・長さ H:MM・原本の時間・印・相手の日）／_時刻の組／_長さ／_月のメモ
  法の線  日またぎの照らし・日またぎの線（日またぎの長さ＝型の所定の幅＋余裕か 口.長すぎる日またぎ）
  出所    _出所・_区間の出所・要確認の時刻・_二つの読みを照らす（読み2 が無ければ 二つの読みが無い）
          ※ 原本の種別・社員の表記を引けない・所定で埋めた時刻 は 口.仕上げる／口._一日（材料を表 A・B にする所で見る）
  円      _額（0 以上の整数の円）／_手当控除（個数×単価・項目と人を引けるか）
"""
from __future__ import annotations

from decimal import Decimal, InvalidOperation

from . import 口
from 芯.時間の字 import 整数の分, 読めない時間の字

from .口 import 日の材料, 分, 外の値, 時刻, 日の種類たち, 行の組みの型, 長すぎる日またぎ

日の鍵 = {"日付", "出退", "外出", "休憩", "区分", "書き足した残業", "印", "備考", "原本の時間", "振替の相手の日", "代休の相手の日",
        "曖昧", "原本の場所", "要確認"}
人の鍵 = {"勤怠の表記", "原本の名前", "日", "読み2", "メモ", "月のメモ"}
二つの読みを照らす欄 = ("出退", "外出", "休憩")


class 二つの読みが無い(ValueError):
    """手書きの時刻の在る人に 2 つ目の読みが無い（K18・既定で止める＝台帳へ書かない）。"""


def 要確認の時刻(文脈, *欄と時刻, 二つの読みが合った: bool = False) -> list[str]:
    """読めた時刻のうち人が確かめる物（手書き・申請で直した はいつも〔2 つの読みが合った手書きを除く〕・ほかは 時間.要確認の時刻）。"""
    return [口.要確認の時刻の理由(欄, 出所, 字) for 欄, 字, 出所 in 欄と時刻
            if 字 and 文脈.要確認の時刻か(欄, 出所, 二つの読みが合った)]


# ---- 日の形と法の線の照らし（口の _一日・_日の答えを当てる・移行 もここを呼ぶ） ----
def 形の検査(a: dict, bs: list[dict], 理由=()) -> list[str]:
    """表 A の 1 行とその日の表 B の行の形（勤怠の形.md 2 節）。外れた所を並べて返す（空・形の点）。"""
    errs = []
    if a["日の種類"] not in 日の種類たち and not (a["日の種類"] == "" and any(
            行の組みの型 in r for r in (*理由, a.get("要確認の理由", "")))):
        # 組が決まらない片方だけの打刻の日は勤務か欠勤かを決めない（行の組みの印で止まる。締めが出と退の時刻か区分で答えて決まる）
        errs.append(外の値("日の種類", a["日の種類"], 日の種類たち))
    労働 = sorted((分(b["始め"]), 分(b["終わり"])) for b in bs if b["区間の種別"] == "労働")
    for b in bs:
        s, e = 分(b["始め"]), 分(b["終わり"])
        if s is None:
            errs.append(f"区間 {b['区間の番号']} の始めが無い")
        elif e is not None and not s < e:
            errs.append(f"区間 {b['区間の番号']} の始めが終わりより後")
        if b["区間の種別"] != "労働" and s is not None and e is not None:
            if not any(x <= s and (y is None or e <= y) for x, y in 労働 if x is not None):
                errs.append(f"区間 {b['区間の番号']}（{b['区間の種別']}）が労働の区間の外")
    for (s1, e1), (s2, e2) in zip(労働, 労働[1:]):
        if e1 is None or (s2 is not None and s2 < e1):
            errs.append("労働の区間が重なる")
    if a["時刻の無い休憩"] != "" and any(b["区間の種別"] == "休憩" for b in bs):
        errs.append("時刻の無い休憩と休憩の区間が同じ日にある")
    if a["時刻の無い労働時間"] != "" and 労働:
        errs.append("時刻の無い労働時間と労働の区間が同じ日にある")
    if (a["日の種類"] in ("勤務", "休日勤務") and not 労働 and a["時刻の無い労働時間"] == "" and a["働いた場所"] != "みなし"
            and not (a["日の種類"] == "勤務" and "定時扱い" in a["印"].split("、"))):
        # 定時扱いの勤務の日は時刻が無くてよい（芯/集計 が会社の所定の始業〜終業か日の所定から数える）
        errs.append("勤務の日に労働の区間も時刻の無い労働時間も無い")
    if a["日の種類"] not in ("勤務", "休日勤務") and 労働:
        errs.append(f"日の種類「{a['日の種類']}」の日に労働の区間がある")
    if a["休暇の種類"] and not a["休暇の単位"]:
        errs.append("休暇の種類があるのに単位が無い")
    if a["休暇の単位"] == "時間" and a["休暇の時間"] == "":
        errs.append("時間の休暇に時間が無い")
    if a["休暇の種類"] == "代休" and not a["代休の相手の日"]:
        errs.append("代休の相手の日が無い")
    return errs


def 日またぎの線(勤務の型: str, 文脈) -> int:
    """その日の勤務の型の日またぎの長さの線（分）。型の線が無ければ 長すぎる日またぎ。"""
    線 = 文脈.型の日またぎの線.get(勤務の型 or "") if isinstance(文脈.型の日またぎの線, dict) else None
    return max(長すぎる日またぎ, 線) if isinstance(線, int) and not isinstance(線, bool) else 長すぎる日またぎ


def 日またぎの照らし(長さたち, 勤務の型: str, 文脈) -> list[str]:
    """日またぎと読んだ労働の区間 [(名, 長さの分)] のうち、その日の勤務の型の線より長い物の理由（法の線の点）。"""
    線 = 日またぎの線(勤務の型, 文脈)
    return [f"{名}を日またぎと読むと {時刻(長さ)} になる（長すぎる・線 {時刻(線)}）" for 名, 長さ in 長さたち if 長さ > 線]


def _字(v) -> str:
    return str(v if v is not None else "").strip()


def _長さ(v) -> int | None:
    """時間の長さの字 → 分（読みの正本 芯/時間の字）。読めない・分に割り切れないは None（呼ぶ側がその日の理由に置く）。"""
    try:
        return 整数の分(v)
    except 読めない時間の字:
        return None


def _組(行: dict, 欄: str) -> list[dict]:
    v = 行.get(欄) or []
    return v if isinstance(v, list) else [v]


def _手書きがあるか(日たち) -> bool:
    return any(_字(v) in 口.二つの読みで決まる出所 for 行 in 日たち or [] for 欄 in ("出退", "外出")
               for z in _組(行, 欄) if isinstance(z, dict) for k, v in z.items() if k == "出所" or k.endswith("の出所"))


def _二つの読みを照らす(日たち: list, 読み2: list) -> tuple[dict, list[str]]:
    """同じ原本の 2 つの読み（互いに見ずに作った物）を日ごとに照らす。→ ({日付の字: [理由]}, 人の全体の理由)。"""
    if len(読み2) != len(日たち):
        return {}, [f"2 つの読みの行の数が合わない（{len(日たち)} 行／{len(読み2)} 行）"]
    out = {}
    for x, y in zip(日たち, 読み2):
        if _字(x.get("日付")) != _字(y.get("日付")):
            return {}, [f"2 つの読みの日の並びが合わない（{_字(x.get('日付'))}／{_字(y.get('日付'))}）"]
        違う = []
        for 欄, 名たち in (("出退", ("出", "退")), ("外出", ("外出", "戻"))):
            a, b = _組(x, 欄), _組(y, 欄)
            for i in range(max(len(a), len(b))):
                za, zb = (a[i] if i < len(a) else {}), (b[i] if i < len(b) else {})
                for 名 in 名たち:
                    s, t = _字(za.get(名)), _字(zb.get(名))
                    if s != t and (分(s) is None or 分(s) != 分(t)):
                        違う.append(口.二つの読みが合わない理由(名, s, t))
        s, t = _字(x.get("休憩")), _字(y.get("休憩"))
        if s != t and (_長さ(s) is None or _長さ(s) != _長さ(t)):
            違う.append(口.二つの読みが合わない理由("休憩", s, t))
        if 違う:
            out.setdefault(_字(x.get("日付")), []).extend(違う)
    return out, []


def _出所(m: 日の材料, z: dict, 鍵: str, 既定: str) -> str:
    出所 = _字(z.get(鍵)) or 既定
    if 出所 not in 口.時刻の出所たち:
        m.理由.append(外の値("時刻の出所", 出所, 口.時刻の出所たち))
        return 既定
    return 出所


def _時刻の組(m: 日の材料, z, 名たち: tuple, 既定の出所: str) -> tuple[str, str, str, str]:
    """{出, 退, 出所?, 出の出所?, 退の出所?} → (始めの字, 終わりの字, 始めの出所, 終わりの出所)。
    出所 は組の両方・<欄>の出所 はその欄だけ（片方だけ手書きの組）。形の外はその日の理由へ。"""
    if not isinstance(z, dict):
        m.理由.append(f"{名たち[0]}と{名たち[1]}の組が形の外（{z}）")
        return "", "", 既定の出所, 既定の出所
    両方 = _出所(m, z, "出所", 既定の出所)
    return (_字(z.get(名たち[0])), _字(z.get(名たち[1])),
            _出所(m, z, f"{名たち[0]}の出所", 両方), _出所(m, z, f"{名たち[1]}の出所", 両方))


def _区間の出所(x: str, y: str) -> str:
    """区間の出所＝打刻でない側（両方が打刻でなければ始めの側）。"""
    return x if x != "打刻" or y == "打刻" else y


def _日(行: dict, 表記: str, 原本の名前: str, 文脈, 既定の出所: str, 照らした: bool, 二つ目: dict, 表の理由: list):
    """日の行 1 つ → 日の材料（日付が決まらない行は None ＝ 表の理由 か 日の無い問い へ）。"""
    if not isinstance(行, dict):
        表の理由.append(口.結べない字の理由(str(行)))
        return None
    日字 = _字(行.get("日付"))
    if not 日字:
        字 = 口.行の字({k: v for k, v in 行.items() if not isinstance(v, (list, dict))})
        表の理由.append(口.結べない字の理由(字 or "日付の無い行"))
        return None
    d = 口.日付を決める(日字, 文脈)
    if d is None:
        表の理由.append(f"日「{日字}」が期間の中の日付に読めない")
        return None
    m = 日の材料(表記, d, 原本の名前)
    m.原本の場所 = _字(行.get("原本の場所"))
    m.理由 += 二つ目.get(日字, [])
    for k in 行:
        if k not in 日の鍵:
            m.理由.append(f"日の行に決まった形に無い欄「{k}」がある")
            m.備考.append(f"{k} {_字(行[k])}")
    for n, z in enumerate(_組(行, "出退"), 1):
        a, b, x, y = _時刻の組(m, z, ("出", "退"), 既定の出所)
        m.理由 += 要確認の時刻(文脈, ("出", a, x), ("退", b, y), 二つの読みが合った=照らした)
        m.労働(a, b, _区間の出所(x, y), 名="出退" if n == 1 else f"出退の {n} 組目")
    for z in _組(行, "外出"):
        a, b, x, y = _時刻の組(m, z, ("外出", "戻"), 既定の出所)
        m.理由 += 要確認の時刻(文脈, ("外出", a, x), ("戻", b, y), 二つの読みが合った=照らした)
        出所 = _区間の出所(x, y)
        if a or b:
            s, e = 分(a), 分(b)
            if s is None or e is None:
                m.理由.append("外出と戻が組にならない")
                m.備考.append(f"外出 {a}〜{b}")
            else:
                m.区間.append(("外出", s, e + 1440 if e <= s else e, 出所))
    for 欄, 列 in (("休憩", "時刻の無い休憩"), ("書き足した残業", "書き足した残業")):
        s = _字(行.get(欄))
        if s:   # 長さは H:MM だけ（数だけの字は分か時間か決まらない・書き足した残業の 0 分は書き違いの見込み＝推さず要確認）
            v = _長さ(s) if ":" in s.replace("：", ":") else None
            if v is None or (v == 0 and 欄 == "書き足した残業"):
                訳 = ("が 0 分" if v is not None else "が H:MM の長さに読めない（分が 60 以上か形の外）" if ":" in s.replace("：", ":")
                      else "が H:MM の長さに読めない（数だけの字は分か時間か決まらない）")
                m.理由.append(f"{欄}「{s}」{訳}")
                m.備考.append(f"{欄} {s}")
            else:
                m.事実[列] = str(v)
    if _字(行.get("区分")):
        m.区分を足す(行["区分"], 文脈)
    for w in 行.get("印") or []:
        if w in 口.印たち:
            m.印.append(w)
        else:
            m.理由.append(外の値("印", w, 口.印たち))
    for 語, v in (行.get("原本の時間") or {}).items():
        w = _長さ(v) if ":" in _字(v) else (int(_字(v)) if _字(v).isdigit() else None)
        if w is None:
            m.理由.append(f"原本の時間「{語} {_字(v)}」が読めない")
            m.備考.append(f"{語} {_字(v)}")
        else:
            m.原本の時間[_字(語)] = w
    for k in 口.相手の日の列:
        if _字(行.get(k)):
            x = 口.相手の日を決める(行[k], 文脈)
            if x is None:   # 字のまま置くと台帳の日付の列で止まる＝要確認に残す
                m.理由.append(f"{k}「{行[k]}」が日付に読めない")
            else:
                m.事実[k] = x
    if 行.get("曖昧"):
        m.理由.append("誰の事か・いつの事かが曖昧")
    if _字(行.get("備考")):
        m.備考.append(_字(行["備考"]))
    m.理由 += [_字(r) for r in 行.get("要確認") or [] if _字(r)]
    return m


def _月のメモ(ms: list, メモ: dict) -> list[str]:
    """月のメモ {語: 回数か分} → 読んだ最後の日の 原本の時間（月の和として照らす用）。数でない値は結べない字の理由。"""
    if not ms:
        return [口.結べない字の理由(f"{語} {v}") for 語, v in (メモ or {}).items() if _字(v)]
    out, m = [], max(ms, key=lambda x: x.日付)
    for 語, v in (メモ or {}).items():
        s = _字(v)
        w = int(s) if s.isdigit() else _長さ(s) if ":" in s else None
        if w is None:
            m.備考.append(f"月のメモ {語} {s}")
            if s:
                out.append(口.結べない字の理由(f"{語} {s}"))
        else:
            m.原本の時間[_字(語)] = m.原本の時間.get(_字(語), 0) + w
    return out


def _額(v):
    try:
        d = Decimal(_字(v).replace(",", "").replace("円", ""))
    except InvalidOperation:
        return None
    return d if d >= 0 and d == d.to_integral_value() else None


def _手当控除(行たち: list, 文脈, 原本の名前: str, 項目の辞書: dict, 単価: dict, out: 口.結果):
    """手当・控除の行 → 毎月同じ額は 人ごとの支給控除（適用開始つき）・毎月変わる額は 月の変動。個数×単価はここで出す（AI が暗算しない）。"""
    for r in 行たち:
        表記 = _字(r.get("勤怠の表記"))
        no = _字(r.get("NO")) or 文脈.社員.get(表記) or f"仮:{表記}"
        項目, 名 = _字(r.get("項目")), _字(r.get("原本の名前")) or 原本の名前
        理由 = ["人をマスタの社員から引けない"] if no.startswith("仮:") else []
        if _字(r.get("個数")):
            n, u = _額(r["個数"]), _額(r.get("単価") or 単価.get(項目, ""))
            額 = n * u if n is not None and u is not None else None
            if 額 is None:
                理由.append(f"{項目} の個数か単価が無い・読めない")
        else:
            額 = _額(r.get("額", ""))
            if 額 is None:
                理由.append(f"{項目} の額「{r.get('額', '')}」が読めない")
        性質 = 項目の辞書.get(項目)
        if 性質 is None:
            理由.append(f"項目「{項目}」がマスタの支給控除の項目に無い")
        値, 開始 = ("" if 額 is None else str(int(額))), _字(r.get("適用開始"))
        if 性質 and 性質.get("毎月同じ") and not 理由 and not 開始:
            理由.append(f"{項目} の適用の月が書いてない")   # 今月で埋めない（空は「一番前から」と読まれる）
        if 性質 and 性質.get("毎月同じ") and not 理由:
            out.人ごとの支給控除.append({"会社": 文脈.会社, "NO": no, "項目": 項目, "額": 値, "適用開始": 開始})
        else:
            out.月の変動.append({"会社": 文脈.会社, "支給月": 文脈.支給月, "NO": no, "項目": 項目, "値": 値,
                             "原本の名前": 名, "確認": 口.要確認 if 理由 else 口.確認済})
        out.要確認 += [{"NO": no, "勤怠の表記": 表記, "日付": "", "理由": x} for x in 理由]


def 読む(値: dict, 文脈, 原本の種別: str = "Excel出勤簿", 原本の名前: str = "", 項目の辞書: dict | None = None,
       単価: dict | None = None) -> 口.結果:
    """決まった形 → 結果（表 A・B・月の変動・人ごとの支給控除・要確認）。原本の種別 は 口.原本の種別たち の語（形の名でなく原本の性質）。
    手書きの時刻の在る人は 読み2 が要る（メールとメモ を除く＝2 つの読みの道の無い手書きはいつも確かめる）。無ければ 二つの読みが無い で止める。"""
    if not isinstance(値, dict) or set(値) - {"人", "手当控除"}:
        raise ValueError(f"決まった形でない（鍵は 人・手当控除 だけ）: {sorted(値) if isinstance(値, dict) else type(値).__name__}")
    人たち = 値.get("人") or []
    既定の出所 = "手書き" if 原本の種別 == "メールとメモ" else "打刻"
    if 原本の種別 != "メールとメモ":
        欠け = [_字(p.get("勤怠の表記")) for p in 人たち if p.get("読み2") is None and _手書きがあるか(p.get("日"))]
        if 欠け:
            raise 二つの読みが無い(
                f"手書きの字の在る表に 2 つ目の読み（読み2）が無い: {'・'.join(欠け)}（同じ原本を前の読みを見ずにもう 1 度読み、"
                "読み2 に渡す。読む前に `python3 月次/口.py 前の読み` で、もう入っている読みを確かめる＝在ればそれを片方にする）")
    全部, 日の無い問い = [], []
    for p in 人たち:
        表記, 名 = _字(p.get("勤怠の表記")), _字(p.get("原本の名前")) or 原本の名前
        日たち = p.get("日") or []
        二つ目, 表の理由 = _二つの読みを照らす(日たち, p["読み2"]) if p.get("読み2") is not None else ({}, [])
        照らした = p.get("読み2") is not None and not 表の理由
        表の理由 += [f"人に決まった形に無い欄「{k}」がある" for k in p if k not in 人の鍵]
        ms = []
        for 行 in 日たち:
            r = []
            m = _日(行, 表記, 名, 文脈, 既定の出所, 照らした, 二つ目, r)
            if m is not None:
                ms.append(m)
            elif 原本の種別 == "メールとメモ" and r and r[0].startswith("日「"):
                # どの日かが決まらない連絡は表 A に置かず、その人の要確認だけにする（他の日を上書きしない）
                日の無い問い.append({"NO": 口.NOを引く(日の材料(表記, "", 名), 文脈), "勤怠の表記": 表記, "日付": "",
                                "理由": f"日付「{_字(行.get('日付'))}」が期間の中の日付に読めない（{_字(行.get('区分'))}）"})
            else:
                表の理由 += r
        表の理由 += _月のメモ(ms, p.get("月のメモ") or {})
        表の理由 += [口.結べない字の理由(x) for x in p.get("メモ") or [] if _字(x)]
        if not 日たち and 原本の種別 != "メールとメモ":   # 日の行が 1 つも無い（2 つの読みの差など他の理由が在っても名指す）
            表の理由.append(口.字の行が無い原本の理由(名))
        if 表の理由:
            if not ms:  # 1 日も読めない人も黙って消さない（置き場の 1 行に理由だけを持たせる。種は決めない）
                ms = [日の材料(表記, 文脈.日付たち()[0], 名, 行がある=False)]
            for m in ms:
                m.理由 += 表の理由
        全部 += ms
    out = 口.仕上げる(全部, 文脈, 原本の種別) if 全部 or not 値.get("手当控除") else 口.結果()
    out.要確認 += 日の無い問い
    if 値.get("手当控除"):
        _手当控除(値["手当控除"], 文脈, 原本の名前, 項目の辞書 or {}, 単価 or {}, out)
    return out
