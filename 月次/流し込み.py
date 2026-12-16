"""流し込み — LLM が作った並び（タブ・行の ID・列・値）を、マスタと年の台帳のタブの格子へ字のまま書く組みと、書いた後の比べ。
中身は見ない（書き方・範囲・法の線・年の台帳の引き継ぎの照らしは 月次/検品.py の仕事）。断るのは置き場の誤り（タブ・列・ID の列が無い・
値が字でない・台帳の行の支給月が殻の形でない・同じ ID の行が 2 つ以上でどこへ書くか決まらない・同じセルへ違う値が 2 つ）と、
空欄（値の字が空・空白だけ）を書く行に `問いの番号` が無いことだけ（docs/設計/流し込みと検品.md §4.1・§5.1）。
番号はコードが列へ足さない。後から検品で空欄を見ない。

ここは Drive を開かない純な組み。読む・書く・年の台帳を起こすは 月次/流し込む.py（命令）が持つ。

並びの 1 行は 3 つの形のどれか:
- セルを書く行: {"タブ": "社員", "ID": {"NO": "12"}, "列": "氏名", "値": "山田", "問いの番号"?: "…"}
  値の字が空（空白だけも）の時は 問いの番号 が要る。空でない値は番号が無くても書く。
  ID は会社の列を除く行の ID の列（マスタは 型の口.行の鍵の列・台帳は 台帳の形.行の鍵の列）を全部持つ（空の字でもよい）。
  会社の列は命令の --会社 から書く。
- 行を書く行（ID の列を持つタブ）: {"タブ": "確定した勤怠", "行": {列: 値, …}}
  行は ID の列を全部持つ。ID の列でない列ごとにセルを書く行と同じに書く（その ID の行が無ければ後ろに足す）。
- 行を足す行（ID の列を持たないタブ・例 調べの記録・賞与の支給一覧）: {"タブ": "調べの記録", "行": {列: 値, …}}
  同じ中身の行が在れば足さない（打ち直しても重ならない）。
台帳のタブは行の支給月（ID か行の「支給月」・殻の形 YYYY.MM支給）の年の台帳 `台帳_<支給年>` へ書く。
列の名は道具の内の名（NO・会社）でも Drive の列の名（社員ID・顧客ID）でもよい。行は消さない（外す行は「外した」の列に訳を書く）。
"""
from __future__ import annotations

from drive口 import 同じ行
from 初期設定 import 型の口
from 芯 import 支給月の字
from 芯.字 import 会社の照らし字

from . import 台帳の形 as 形   # 月次/__init__.py が先に読んだ同じ物（月次_台帳の形）

シート = "マスタ"


def _字(v) -> str:
    return "" if v is None else str(v)


def マスタのタブたち() -> tuple[str, ...]:
    return tuple(型の口.マスタのタブたち())


def 台帳のタブたち() -> tuple[str, ...]:
    """年の台帳の型のタブ（内の名）。"""
    return tuple(k for k, (s, _) in 形.タブたち.items() if s == 形.台帳)


def タブたち() -> tuple[str, ...]:
    """流し込めるタブ（マスタの型のタブ＋年の台帳の型のタブ・内の名）。"""
    return マスタのタブたち() + tuple(t for t in 台帳のタブたち() if t not in マスタのタブたち())


def シートの名(場: tuple[str, int | None]) -> str:
    """場（タブ, 年）→ Drive の物の名（マスタ か 台帳_<年>）。"""
    return 型の口.名(シート) if 場[1] is None else 型の口.台帳の名(場[1])


def 場(x) -> tuple[tuple[str, int | None] | None, str | None]:
    """並びの 1 行 → ((タブ, 年), None)。年はマスタなら None・台帳なら支給月の年。置き場が決まらなければ (None, 訳)。"""
    if not isinstance(x, dict):
        return None, "並びの行が {タブ, ID, 列, 値} か {タブ, 行} の形でない"
    タブ = x.get("タブ")
    if タブ in マスタのタブたち():
        return (タブ, None), None
    if タブ not in 台帳のタブたち():
        return None, f"タブ「{タブ}」はマスタと年の台帳の型に無い（流し込めるタブ: {'・'.join(タブたち())}）"
    元 = x.get("ID") if "ID" in x else x.get("行")
    月 = 元.get("支給月") if isinstance(元, dict) else None
    if not isinstance(月, str) or not 支給月の字.その形か(月, "殻") or not 支給月の字.読む(月):
        return None, f"台帳のタブ「{タブ}」の行は支給月を殻の形（YYYY.MM支給）で持つ（どの年の台帳へ書くか決める）: {月!r}"
    return (タブ, 支給月の字.読む(月)[0]), None


def _読み替え(年: int | None) -> dict[str, str]:
    return 型の口.Driveの列の読み替え(型の口.名(シート) if 年 is None else 型の口.台帳の名())


def _Driveの列(名: str, 年: int | None = None) -> str:
    return _読み替え(年).get(名, 名)


def _会社の列(年: int | None = None) -> str:
    return _Driveの列("会社", 年)


def _鍵の列(タブ: str, 年: int | None) -> list[str]:
    鍵 = 型の口.行の鍵の列(タブ) if 年 is None else 形.行の鍵の列.get(タブ, ())
    return [c for c in 鍵 if c != "会社"]


def _内の列(D: str, 年: int | None) -> str:
    """Drive の列の名 → 道具の内の名（読み替えの無い列はそのまま）。"""
    戻し = {v: k for k, v in _読み替え(年).items()}
    return 戻し.get(D, D)


_空欄の訳 = "空欄を書く行に問いの番号が無い（空欄には問いの番号を付ける）"


def 空欄の訳(値, 番号) -> str:
    """空の字を書く時、問いの番号が無ければ訳。字でない値・空でない値は ""（ここでは断らない）。"""
    if isinstance(値, str) and not 値.strip() and not _字(番号).strip():
        return _空欄の訳
    return ""


def _広げる(並び: list) -> list[tuple[int, dict]]:
    """行を書く行（ID の列を持つタブの {タブ, 行}）を、ID の列でない列ごとのセルを書く行へ広げる（何番目は元の行の番号）。
    ID の列が行に足りない・値の列が無い行は、訳の印を付けて渡す（組む が断る）。
    元の行の 問いの番号 は、広げたセルの行へ写す（空欄の印。コードは列へ足さない）。"""
    出: list[tuple[int, dict]] = []
    for i, x in enumerate(並び):
        p, _ = 場(x)
        行 = x.get("行") if isinstance(x, dict) else None
        if p is None or not isinstance(行, dict) or not 行 or not _鍵の列(*p):
            出.append((i, x))
            continue
        年 = p[1]
        D = {_Driveの列(k, 年): v for k, v in 行.items()}
        要るD = {_Driveの列(c, 年): c for c in _鍵の列(*p)}
        足りない = [c for d, c in 要るD.items() if d not in D]
        if 足りない:
            出.append((i, {**x, "_訳": f"行の ID の列が行に無い: {'・'.join(足りない)}"}))
            continue
        ID = {c: D[d] for d, c in 要るD.items()}
        値の列 = [d for d in D if d not in 要るD and d != _会社の列(年)]
        if not 値の列:
            出.append((i, {**x, "_訳": "行に ID の列の外の列が無い（書く値が無い）"}))
            continue
        番号 = x.get("問いの番号")
        for d in 値の列:
            セル = {"タブ": x["タブ"], "ID": ID, "列": _内の列(d, 年), "値": D[d]}
            if "問いの番号" in x:
                セル["問いの番号"] = 番号
            出.append((i, セル))
    return 出


def 場たち(並び: list) -> set[tuple[str, int | None]]:
    """並びが書く場（タブ, 年）の全部（置き場の決まらない行は数えない）。命令が先に読む格子・起こす台帳を決める。"""
    return {p for x in 並び for p in [場(x)[0]] if p is not None}


def 組む(並び: list, 格子たち: dict[tuple[str, int | None], list[list]], 顧客ID: str) -> dict:
    """並びと、場（タブ・内の名, 年〔マスタは None〕）ごとに読んだ Drive の格子（1 行目が見出し）→ 書く組み。
    返り: {"書く": {場: [(行番号, 列番号, 値, 前の値)]}（1 起点）,
           "足す": {場: [[値…]]}（見出しの幅の行・格子の後ろへ足す）,
           "書けなかった": [{何番目, タブ, 行の ID, 列, 訳}],
           "同じだった": 数（もう同じ字が入っていたセル＝書かない）,
           "替わった行": {場: [{内の列: 値}]}（値が替わる行の書いた後の形・足す行）}。"""
    書く: dict[tuple, dict[tuple[int, int], tuple[str, str, int]]] = {}
    足す: dict[tuple, list[dict[str, str]]] = {}         # 足す行（Drive の列 → 値）
    足すID: dict[tuple, list[tuple]] = {}                 # 足す行の ID（同じ ID の値を 1 行にまとめる）
    書けなかった: list[dict] = []
    同じだった = 0
    照らし顧客 = 会社の照らし字(顧客ID)
    セルの値: dict[tuple, list[tuple]] = {}   # (場, 在る|足す, セル) → [(何番目, 行, 値, 今と同じか)]

    def 断る(i, x, 訳):
        書けなかった.append({"何番目": i, "タブ": x.get("タブ") if isinstance(x, dict) else None,
                        "行の ID": x.get("ID") if isinstance(x, dict) else None,
                        "列": x.get("列") if isinstance(x, dict) else None, "訳": 訳})

    for i, x in _広げる(並び):
        p, 訳 = 場(x)
        if p is None:
            断る(i, x if isinstance(x, dict) else {}, 訳)
            continue
        if x.get("_訳"):
            断る(i, x, x["_訳"])
            continue
        タブ, 年 = p
        格子 = 格子たち.get(p)
        if not 格子:
            断る(i, x, f"{シートの名(p)} のタブ「{タブ}」の見出しが読めない（タブが空）")
            continue
        見出し = [_字(c).strip() for c in 格子[0]]
        鍵 = _鍵の列(タブ, 年)
        会社列 = _会社の列(年)

        if "行" in x:   # 行を足す形
            行 = x.get("行")
            if not isinstance(行, dict) or not 行:
                断る(i, x, "「行」が {列: 値} の形でない")
                continue
            d = {_Driveの列(k, 年): v for k, v in 行.items()}
            無い列 = [k for k in d if k not in 見出し]
            字でない = [k for k, v in d.items() if not isinstance(v, str)]
            if 無い列 or 字でない:
                断る(i, x, ("列が見出しに無い: " + "・".join(無い列) if 無い列 else "")
                    + ("・" if 無い列 and 字でない else "") + ("値が字でない: " + "・".join(字でない) if 字でない else ""))
                continue
            if 会社列 in 見出し and not d.get(会社列):
                d[会社列] = 顧客ID
            鍵D = {_Driveの列(c, 年) for c in 鍵}
            空の列 = [k for k, v in d.items() if k not in 鍵D and k != 会社列 and 空欄の訳(v, x.get("問いの番号"))]
            if 空の列:
                断る(i, x, _空欄の訳 + f"（{'・'.join(空の列)}）")
                continue
            組んだ = [d.get(h, "") for h in 見出し]
            if any(同じ行(r, 組んだ) for r in 格子[1:]) or any(同じ行([r.get(h, "") for h in 見出し], 組んだ) for r in 足す.get(p, [])):
                同じだった += 1
                continue
            足す.setdefault(p, []).append(d)
            足すID.setdefault(p, []).append(None)
            continue

        ID, 列, 値 = x.get("ID"), x.get("列"), x.get("値")
        if not isinstance(ID, dict):
            断る(i, x, "「ID」が {列: 値} の形でない")
            continue
        if not 鍵:
            断る(i, x, f"タブ「{タブ}」は行の ID を持たない＝{{タブ, 行}} の形で足す")
            continue
        IDのD = {_Driveの列(k, 年): _字(v) for k, v in ID.items() if k != "会社" and _Driveの列(k, 年) != 会社列}
        要るD = [_Driveの列(c, 年) for c in 鍵]
        足りない = [c for c in 要るD if c not in IDのD]
        余り = [c for c in IDのD if c not in 要るD]
        if 足りない or 余り:
            断る(i, x, f"行の ID の列は {'・'.join(要るD)}（会社は --会社 から書く）"
                + (f"・足りない: {'・'.join(足りない)}" if 足りない else "") + (f"・ID の列でない: {'・'.join(余り)}" if 余り else ""))
            continue
        列D = _Driveの列(_字(列), 年)
        if 列D not in 見出し or 列D == 会社列 or 列D in 要るD:
            断る(i, x, f"列「{列}」は {タブ} の見出しに無いか、ID の列（ID の列は ID に書く）")
            continue
        if not isinstance(値, str):
            断る(i, x, "値が字でない（字のまま渡す・例 \"12000\"）")
            continue
        if 訳 := 空欄の訳(値, x.get("問いの番号")):
            断る(i, x, 訳)
            continue
        if 会社列 not in 見出し or any(c not in 見出し for c in 要るD):
            断る(i, x, f"{タブ} の見出しに ID の列（{会社列}・{'・'.join(要るD)}）が無い")
            continue
        ci = 見出し.index(会社列)
        idx = [見出し.index(c) for c in 要るD]
        キー = tuple(IDのD[c] for c in 要るD)
        当たり = [n for n, r in enumerate(格子[1:], start=2)
               if 会社の照らし字(_字(r[ci] if ci < len(r) else "")) == 照らし顧客
               and tuple(_字(r[j] if j < len(r) else "") for j in idx) == キー]
        if len(当たり) > 1:
            断る(i, x, f"同じ ID の行が {len(当たり)} 行在る（{'・'.join(map(str, 当たり))} 行目）＝どちらへ書くか決まらない。重なった行を直してから流し込む")
            continue
        if 当たり:
            n = 当たり[0]
            r = 格子[n - 1]
            c = 見出し.index(列D)
            前 = _字(r[c] if c < len(r) else "")
            k = (n, c + 1)
            セルの値.setdefault((p, "在る", k), []).append((i, x, 値, 前 == 値))
            if 前 != 値:
                書く.setdefault(p, {})[k] = (値, 前, i)
            continue
        # その ID の行が無い＝後ろに足す（同じ ID の値は 1 行に）
        ids = 足すID.setdefault(p, [])
        rows = 足す.setdefault(p, [])
        セルの値.setdefault((p, "足す", (キー, 列D)), []).append((i, x, 値, False))
        if キー in ids:
            rows[ids.index(キー)][列D] = 値
        else:
            d = {会社列: 顧客ID, **dict(zip(要るD, キー)), 列D: 値}
            ids.append(キー)
            rows.append(d)

    # 同じセルへ渡した値を全部集めてから決める（並びの順で結果が変わらない）。違う値が 2 つ以上なら、
    # そのセルへの値は 1 つも書かず、全部を断る（どちらか決まらない）。値が 1 つなら、今のセルと同じ物だけ「同じだった」。
    for (タブ, 種, k), 値たち in セルの値.items():   # タブ＝場（タブ, 年）
        if len({v for _, _, v, _ in 値たち}) > 1:
            if 種 == "在る":
                書く.get(タブ, {}).pop(k, None)
            else:
                キー, 列D = k
                d = 足す[タブ][足すID[タブ].index(キー)]
                d.pop(列D, None)
            for i, x, _, _ in 値たち:
                断る(i, x, "同じセルへ違う値が並びに 2 つ以上在る＝どれを書くか決まらない（このセルへは 1 つも書かない）")
        elif 値たち[0][3]:
            同じだった += len(値たち)
    # 値の列が全部ぶつかって ID の列しか残らない足す行は足さない（空の行を作らない）
    for タブ in list(足す):
        残る = {(キー, 列D) for (t, 種, (キー, 列D)) in [k for k in セルの値 if k[1] == "足す"] if t == タブ
                and len({v for _, _, v, _ in セルの値[(t, 種, (キー, 列D))]}) == 1}
        保つ = [j for j, キー in enumerate(足すID[タブ]) if キー is None or any(k == キー for k, _ in 残る)]
        足す[タブ] = [足す[タブ][j] for j in 保つ]
        足すID[タブ] = [足すID[タブ][j] for j in 保つ]
    書けなかった.sort(key=lambda r: r["何番目"])
    書く出し = {t: [(n, c, v, 前) for (n, c), (v, 前, _) in sorted(d.items())] for t, d in 書く.items() if d}
    足す出し = {}
    for t, rows in 足す.items():
        見出し = [_字(c).strip() for c in 格子たち[t][0]]
        if rows:
            足す出し[t] = [[d.get(h, "") for h in 見出し] for d in rows]
    return {"書く": 書く出し, "足す": 足す出し, "書けなかった": 書けなかった, "同じだった": 同じだった,
            "替わった行": 替わった行(書く出し, 足す出し, 格子たち)}


def 替わった行(書く出し: dict, 足す出し: dict, 格子たち: dict) -> dict[tuple, list[dict[str, str]]]:
    """書く組みで値が替わる行（書く後の行・足す行）→ {場: [{内の列: 値}]}。同じ字のセルは 書く に入らない＝本当に替わった行だけ。
    流し込む が締めた人を開く時に読む（中身はここで見ない）。"""
    out: dict[tuple, list[dict[str, str]]] = {}
    for p in dict.fromkeys([*書く出し, *足す出し]):
        格子 = 格子たち[p]
        見出し = [_字(c).strip() for c in 格子[0]]
        内 = [_内の列(h, p[1]) for h in 見出し]
        行たち = []
        for n in sorted({n for n, _, _, _ in 書く出し.get(p, [])}):
            r = [_字(v) for v in 格子[n - 1]] + [""] * max(0, len(見出し) - len(格子[n - 1]))
            for m, c, v, _ in 書く出し[p]:
                if m == n:
                    r[c - 1] = v
            行たち.append(dict(zip(内, r)))
        行たち += [dict(zip(内, r)) for r in 足す出し.get(p, [])]
        if 行たち:
            out[p] = 行たち
    return out


def 支払済みか(表, 会社たち, 支給月) -> str:
    """その会社×支給月が支払済み（平均賃金の元の 記録の元＝計算）なら訳。空なら書いてよい。

    表が None・空・見出しが読めない・会社・支給月・記録の元 が無いときは、未払いとみなさず訳を返す（書かない）。
    会社たちは呼び名と顧客ID（行の会社も含めてよい）。どれかと合う計算の行で支払済み。"""
    from 芯.字 import 同じ会社か
    月 = 支給月の字.読む(支給月)
    誰 = f"{'・'.join(str(c) for c in 会社たち if str(c or '').strip()) or '?'} の {支給月の字.字にする(*月, '殻') if 月 else 支給月}"
    if 表 is None:
        return f"{誰}: 平均賃金の元のタブが無い。支払済みか照らせないので書かない"
    if not isinstance(表, (list, tuple)) or (表 and not isinstance(表[0], (list, tuple))):
        return f"{誰}: 平均賃金の元が読めない。支払済みか照らせないので書かない"
    if not 表:
        return f"{誰}: 平均賃金の元の見出しが無い。支払済みか照らせないので書かない"
    頭 = [str(c).strip() for c in 表[0]]
    if "会社" not in 頭 or "支給月" not in 頭 or "記録の元" not in 頭:
        return f"{誰}: 平均賃金の元の見出しに 会社・支給月・記録の元 が無い。支払済みか照らせないので書かない"
    社 = [c for c in 会社たち if str(c or "").strip()]
    for r in 形.行たち(表):
        if str(r.get("記録の元") or "").strip() != "計算":
            continue
        if 支給月の字.読む(r.get("支給月")) != 月:
            continue
        if any(同じ会社か(r.get("会社"), c) for c in 社):
            return f"{誰} は支払済みの月（平均賃金の元の 記録の元＝計算）。書かない"
    return ""


def 並びの支払済み(並び, 年の表: dict, 会社たち) -> str:
    """並びが年の台帳の月へ書くとき、その月が支払済みか照らせなければ訳。マスタだけの並びは空。

    年の表: {年: 平均賃金の元の格子}。年が無い・値が None はタブが無い（未払いとみなさない）。"""
    for x in 並び or ():
        if not isinstance(x, dict):
            continue
        p, _訳 = 場(x)
        if not p or p[1] is None:
            continue
        元 = x.get("行") if isinstance(x.get("行"), dict) else x.get("ID")
        月 = 元.get("支給月") if isinstance(元, dict) else None
        社 = [*( [元.get("会社")] if isinstance(元, dict) else [] ), *会社たち]
        if 訳 := 支払済みか(年の表.get(p[1]), 社, 月):
            return 訳
    return ""


def 比べる(渡した: list[tuple[str, int, int, str]], 読み直し: list[str]) -> list[dict]:
    """[(タブ, 行番号, 列番号, 渡した字)] と、同じ並びで読み直したセルの字 → 入った字が違う物 [{タブ, 行, 列, 渡した字, 入った字}]。"""
    from drive口 import 列の字
    return [{"タブ": t, "セル": f"{列の字(c)}{n}", "渡した字": v, "入った字": got}
            for (t, n, c, v), got in zip(渡した, 読み直し) if got != v]
