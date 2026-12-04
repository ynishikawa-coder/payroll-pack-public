"""控えから戻す — 移しの部品が崩れ、同じ命令の回し直しでも戻らない時、9_履歴 の控えから元のシートの値を戻す口（V44・計画 §6 崩れた時）。
道具/移しを当てる.py の `--戻す <YYYY-MM-DD_HHMMSS>` だけが呼ぶ（移しの文脈の口＝前の版の Drive・移しの途中の Drive も引ける）。

  - 戻す元: 9_履歴 の、渡した時か後の移しの記録（道具/移しを当てる.py・道具/移し/ の記録）が 控え に並べた控え（名は drive口/置き場.py
    控えの名＝`控え_<YYYY-MM-DD>_<HHMMSS>_<元の名>`）だけを、元の名ごとに一番早い 1 冊＝その時の回しが最初に書く前の値。
    その時か後に移しでない道具の記録・どの記録にも無い控えが在れば戻さず止める（後の正しい書きを控えの値で消さない）。事務所に 1 冊の物（マスタなど）は会社を跨ぐが、1 社ずつ移す時は
    その社の回しの初めの控え＝前の社までは移した値に戻る（前の社の移しは消さない）。
  - 元: 元の名が事務所の物の名ならその物、`<顧客ID>_<物の名>` なら管理表「置き場」のその会社の物（引くのは版を照らす口だけ）。
  - 戻し方: タブごとにセルを型と表示の形つきで読み（セルを読む＝人が入れた値の種〔字・数・真偽・式〕・値・numberFormat）、
    控えと違う行の塊だけを控えのセルのまま書き戻す（セルを書く＝数は数・日付は数と日付の形・空は値も形も外す。
    控えより長い所は空で消す）。種か形が違うだけのセル（移しが数を字で書いた等）も違うと数える＝控えの型と形に戻る。
    控えの式のセルは書かない: 式だけのタブ（A1 に式 1 つ）は 式を書く、ほかの式のセルは避けて書き、
    避けたセル自身が違えば 戻せない として並べ、--当てる でも何も書かずに止める（人が戻す）。控えに無いタブ（移しが作った）は消す口が無い＝中身を空けて名を並べる。
  - 書く前に、今の（崩れた）値を同じ控えの口で 9_履歴 へ控え、記録（移しを戻した記録_<時>.json・状態 当て中→済んだ／止まった）を置く
    ＝戻しも戻せる。戻した後に読み直して控えと照らす。Drive の版は書かない（移しは版を最後に書く＝崩れた時は前の版のまま）。
出す字に id・鍵・セルの値を入れない（元の名・タブ・行の数・数だけ）。
"""
from __future__ import annotations

import json
from datetime import datetime

import drive口
from drive口 import 置き場 as 置き場の口
from 初期設定 import 型の口
from 道具.移し import _記録の口 as 記

記録の頭 = "移しを戻した記録_"   # 名の形は 道具/移しを当てる.py の 移しを当てた記録_ と同じ（Drive の型.md §2「口の記録」）
時の形 = "%Y-%m-%d_%H%M%S"
シートのmime = "application/vnd.google-apps.spreadsheet"
部品の頭 = "道具/移し/"   # 記録の 道具（月の表は 命令）がこの頭か、呼ぶ表の命令の名で始まる物＝移しの回し


class 戻せない(RuntimeError):
    """控えが引けない・元が引けない・控えのとおりに戻らない（訳に id・値を入れない）。"""


def 時を読む(字: str) -> datetime:
    """`YYYY-MM-DD_HHMMSS`（記録と控えの名の時の字）→ 時。違う形は 戻せない。"""
    try:
        return datetime.strptime(字, 時の形)  # noqa: DTZ007 — 名の時の字と比べるだけ
    except ValueError:
        raise 戻せない(f"戻す時「{字}」が {時の形} の形でない（記録・控えの名の時の字を渡す）") from None


def _控えの元と時(名: str) -> tuple[str, datetime] | None:
    頭 = 置き場の口.控えの頭
    if not 名.startswith(頭):
        return None
    本 = 名[len(頭):]
    try:
        時 = datetime.strptime(本[:17], 時の形)  # noqa: DTZ007
    except ValueError:
        return None
    if 本[17:18] != "_" or not 本[18:] or 置き場の口.控えの名(本[18:], 時) != 名:
        return None
    return 本[18:], 時


def _記録の時(名: str) -> datetime | None:
    """`<頭><YYYY-MM-DD_HHMMSS>.json`（_記録の口 の名）→ 時。違う形は None。"""
    if not 名.endswith(".json") or len(名) < 22:
        return None
    try:
        return datetime.strptime(名[-22:-5], 時の形)  # noqa: DTZ007
    except ValueError:
        return None


def _移しの記録か(記録: dict, 命令: str) -> bool:
    道具 = str(記録.get("道具") or 記録.get("命令") or "")
    return 道具.startswith((命令, 部品の頭))


def 戻す控え(口, 根id: str, 時: datetime, 命令: str) -> dict[str, dict]:
    """崩れた回しの記録が持つ控えだけを、元の名ごとに一番早い 1 冊 → {元の名: {"id", "名"}}。
    9_履歴 の 時 か後の記録を読み、移しの道具（呼ぶ表の命令＝命令・道具/移し/）の記録の 控え を候補にする
    （移しを戻した記録_ とその控え＝戻す前の値は候補にも外れにも数えない＝戻しの回し直しは同じ候補）。
    時 か後に、移しでない道具の記録・どの記録にも無い控え・読めない記録が在れば、後の正しい書きを消さないよう 戻せない。
    移しの記録が 1 つも無ければ 戻せない（9_履歴 が無ければ {}）。"""
    履歴 = 口.名で引く(根id, 型の口.名("履歴"))
    if 履歴 is None:
        return {}
    子 = 口.子を並べる(履歴["id"])
    控えたち: dict[str, dict] = {}
    候補: set[str] = set()
    戻しの控え: set[str] = set()
    外れ: list[str] = []
    移しの記録 = 0
    for x in 子:
        元時 = _控えの元と時(x["name"])
        if 元時 is not None:
            if 元時[1] >= 時:
                控えたち[x["name"]] = x
            continue
        t = _記録の時(x["name"])
        if t is None or t < 時:
            continue
        try:
            記録 = json.loads(口.字を読む(x["id"]))
        except (ValueError, TypeError):
            記録 = None
        if not isinstance(記録, dict):
            外れ.append(f"{x['name']}（記録として読めない）")
            continue
        名たち = 記.控えの名たち(記録)
        if x["name"].startswith(記録の頭):
            戻しの控え.update(名たち)
        elif _移しの記録か(記録, 命令):
            移しの記録 += 1
            候補.update(名たち)
        else:
            外れ.append(f"{x['name']}（移しでない道具の記録）")
    外れ += [f"{n}（どの記録の 控え にも無い）" for n in sorted(控えたち) if n not in 候補 and n not in 戻しの控え]
    if 外れ:
        raise 戻せない(f"{時:{時の形}} か後に、崩れた回しのでない書きが在る＝控えへ戻すと後の書きを消す: " + "、".join(外れ)
                     + "（人が控えから戻す）")
    if not 移しの記録:
        raise 戻せない(f"9_履歴 に {時:{時の形}} か後の移しの記録が無い（戻す時は崩れた回しの記録の名の時を渡す）")
    out: dict[str, tuple[datetime, dict]] = {}
    for n in 候補:
        x = 控えたち.get(n)
        if x is None or x.get("mimeType", シートのmime) != シートのmime:   # 戻すのはシートの控えだけ（時 より前・消えた控えは数えない）
            continue
        元, t = _控えの元と時(n)
        if 元 not in out or t < out[元][0]:
            out[元] = (t, {"id": x["id"], "名": n})
    return {k: v for k, (_, v) in sorted(out.items())}


def 元を引く(口, 根id: str, 元の名: str) -> tuple[str, str]:
    """控えの元の名 → (顧客ID か "", シートid)。事務所の物はその名、会社の物は `<顧客ID>_<物の名>`（控える口と同じ組み方）。"""
    事務所 = 置き場の口.事務所の物(口, 根id)
    if 元の名 in 事務所:
        return "", 事務所[元の名]
    for r in 置き場の口._登録を読む(口, 根id)[2]:   # 名に _ を含む顧客ID も引ける＝頭が一覧の顧客ID と合う物を探す
        c = r[型の口.顧客IDの列()]
        if 元の名.startswith(f"{c}_"):
            置き = 置き場の口.会社の置き場(口, 根id, c)
            本 = 元の名[len(c) + 1:]
            if 本 in 置き and 本 not in 事務所:
                return 置き["顧客ID"], 置き[本]
    raise 戻せない(f"控えの元「{元の名}」が事務所の物にも会社の置き場にも無い")


空 = ("", "", "")   # 空のセル（値も表示の形も無い）


def _セル(c) -> tuple:
    """セル → (種, 値, 形の字)。セルを読む の dict・揃えた tuple・試験が直に置いた値（字・数・真偽）を同じ形に揃える
    （形の字＝numberFormat を鍵の並びで固めた JSON＝比べられる・空は ""）。"""
    if isinstance(c, tuple):
        return c
    if isinstance(c, dict):
        種 = c.get("種", "")
        形 = c.get("形")
        return (種, c.get("値", "") if 種 else "", json.dumps(形, sort_keys=True, ensure_ascii=False) if 形 else "")
    if c is None or c == "":
        return 空
    if isinstance(c, bool):
        return ("真偽", c, "")
    if isinstance(c, (int, float)):
        return ("数", int(c) if isinstance(c, float) and c.is_integer() else c, "")
    return ("式" if str(c).startswith("=") else "字", str(c), "")


def _揃える(g: list) -> list[list[tuple]]:
    out = [[_セル(c) for c in r] for r in g]
    for r in out:
        while r and r[-1] == 空:
            r.pop()
    while out and not out[-1]:
        out.pop()
    return out


def _式か(c: tuple) -> bool:
    """書かないセル＝式（値で書くと字になる）と誤り（人が入れた値として書けない）。"""
    return c[0] in ("式", "誤り")


def _書くセル(c: tuple) -> dict:
    """揃えたセル → セルを書く の 1 セル。"""
    return {"種": c[0], "値": c[1], "形": json.loads(c[2]) if c[2] else None}


def _式だけ(g: list[list[tuple]]) -> bool:
    return len(g) == 1 and len(g[0]) == 1 and g[0][0][0] == "式"


def _列の字(n: int) -> str:
    s = ""
    n += 1
    while n:
        n, r = divmod(n - 1, 26)
        s = chr(65 + r) + s
    return s


def タブの書き(控え: list[list[tuple]], 今: list[list[tuple]]) -> dict:
    """1 タブの控えと今（どちらも セルを読む で読んで揃えた格子）→ {"式": 式か None, "書く": [(セル, セルの格子)], "戻せない": [行番号]}。
    違う行の塊を 1 回で書く（控えより長い所は空）。控えの式のセルは書かない（値で書くと字になる）＝塊に式が在れば行ごと・
    式を避けた所だけ書き、式のセル自身が違えば 戻せない に行番号（1 起点）を並べる。"""
    if 控え == 今:
        return {"式": None, "書く": [], "戻せない": []}
    if _式だけ(控え):
        return {"式": 控え[0][0][1], "書く": [], "戻せない": []}
    n = max(len(控え), len(今))
    幅 = max([len(r) for r in 控え + 今] or [1])

    def 行(g, i):
        r = g[i] if i < len(g) else []
        return r + [空] * (幅 - len(r))

    違う = [i for i in range(n) if 行(控え, i) != 行(今, i)]
    塊: list[list[int]] = []
    for i in 違う:
        if 塊 and 塊[-1][-1] == i - 1:
            塊[-1].append(i)
        else:
            塊.append([i])
    書く, 戻 = [], []
    for b in 塊:
        if not any(_式か(c) for i in b for c in 行(控え, i)):
            書く.append((f"A{b[0] + 1}", [行(控え, i) for i in b]))
            continue
        for i in b:
            元, 今の行 = 行(控え, i), 行(今, i)
            if any(_式か(c) and c != 今の行[j] for j, c in enumerate(元)):
                戻.append(i + 1)
            j = 0
            while j < 幅:   # 式でない違うセルの続きを 1 回で書く
                if _式か(元[j]) or 元[j] == 今の行[j]:
                    j += 1
                    continue
                k = j
                while k < 幅 and not _式か(元[k]) and 元[k] != 今の行[k]:
                    k += 1
                書く.append((f"{_列の字(j)}{i + 1}", [元[j:k]]))
                j = k
    return {"式": None, "書く": 書く, "戻せない": 戻}


def _読む(口, sid: str, タブ: str) -> list[list[tuple]]:
    return _揃える(口.セルを読む(sid, タブ))


def 案を組む(口, 根id: str, 時: datetime, 命令: str) -> dict:
    """戻す案（読むだけ）→ {"時", "物": [{元の名, 顧客ID, 控え, シート, タブ: {タブ: {...}}, 移しが作ったタブ}]}。"""
    控えたち = 戻す控え(口, 根id, 時, 命令)
    if not 控えたち:
        raise 戻せない(f"9_履歴 に {時:{時の形}} か後の控えが無い（戻す時は崩れた回しの記録・控えの名の時を渡す）")
    物 = []
    for 元の名, 控え in 控えたち.items():
        顧客ID, sid = 元を引く(口, 根id, 元の名)
        控えのタブ = 口.タブを並べる(控え["id"])
        版 = 口.版を読む(sid)   # 読んだ時の版（書く前に照らす＝案と書く間に人が書いたら書かない）
        今のタブ = 口.タブを並べる(sid)
        タブ = {}
        for t in 控えのタブ:
            元g = _読む(口, 控え["id"], t)
            今g = _読む(口, sid, t) if t in 今のタブ else []
            書き = タブの書き(元g, 今g)
            書き["足す"] = t not in 今のタブ
            書き["控えの大きさ"] = (max(len(元g), 1), max([len(r) for r in 元g] or [1]))
            if 書き["式"] or 書き["書く"] or 書き["戻せない"] or 書き["足す"]:
                タブ[t] = 書き
        作った = {}
        for t in 今のタブ:
            if t in 控えのタブ:
                continue
            g = _読む(口, sid, t)
            if g:
                作った[t] = タブの書き([], g)
            else:
                作った[t] = {"式": None, "書く": [], "戻せない": []}
        物.append({"元の名": 元の名, "顧客ID": 顧客ID, "控え": 控え["名"], "_控えid": 控え["id"], "_シート": sid, "_版": 版,
                   "タブ": タブ, "移しが作ったタブ": 作った})
    return {"時": f"{時:{時の形}}", "命令": 命令, "物": 物}


def 見せる(案: dict) -> dict:
    """出す字（id・値を入れない）。"""
    def 数(w):
        return {"書く塊": len(w["書く"]), "書く行": sum(len(v) for _, v in w["書く"]), "式を書く": bool(w["式"]),
                "戻せない行": w["戻せない"], **({"タブを足す": True} if w.get("足す") else {})}
    return {"時": 案["時"], "物": [{"元の名": x["元の名"], "顧客ID": x["顧客ID"], "控え": x["控え"],
                                  "戻すタブ": {t: 数(w) for t, w in x["タブ"].items()},
                                  "移しが作ったタブ（消す口が無い＝中身を空ける）": {t: 数(w) for t, w in x["移しが作ったタブ"].items()}}
                                 for x in 案["物"]]}


def 書く物が在る(案: dict) -> bool:
    return any(x["タブ"] or any(w["書く"] for w in x["移しが作ったタブ"].values()) for x in 案["物"])


def 戻せない物(案: dict) -> list[str]:
    return [f"{x['元の名']}／{t} {w['戻せない']} 行（控えの式のセルが今と違う）" for x in 案["物"]
            for t, w in x["タブ"].items() if w["戻せない"]]


def _書く(口, sid: str, タブ: str, セル: str, 格子: list[list[tuple]]) -> None:
    行, 列 = drive口.セルの番地(セル)
    口.セルを書く(sid, タブ, 行 - 1, 列 - 1, [[_書くセル(c) for c in r] for r in 格子])


def 当てる(口, 根id: str, 案: dict, *, 今: datetime, 道具: str) -> dict:
    """戻す案を書く。書く前に今の値を 9_履歴 へ控え、記録を置く（置けなければ書かない）。書いた後に読み直して控えと照らす。
    → {"記録", "控え", "数"}。照らしが合わない・書けない時は 戻せない（記録は 止まった で残す）。"""
    触る = [x for x in 案["物"] if x["タブ"] or any(w["書く"] for w in x["移しが作ったタブ"].values())]
    if not 触る:
        return {"記録": None, "控え": [], "数": {}}
    今 = 記.空いた時(口, 根id, 今, 記録の頭, [x["元の名"] for x in 触る])
    控え = [置き場の口.会社の物を控える(口, 根id, x["顧客ID"], x["元の名"][len(x["顧客ID"]) + 1:], 今) if x["顧客ID"]
           else 置き場の口.事務所の物を控える(口, 根id, x["元の名"], 今) for x in 触る]
    数 = {x["元の名"]: {"タブを足す": 0, "式を書く": 0, "書いた塊": 0, "空けたタブ": 0} for x in 触る}
    記録 = {"いつ": 今.isoformat(timespec="seconds"), "道具": 道具, "戻す時": 案["時"],
            "戻す元の控え": {x["元の名"]: x["控え"] for x in 触る}, "控え": 控え, "数": 数}
    名, fid = 記.始める(口, 根id, 記録の頭, 記録, 今)
    訳 = None
    try:
        for x in 触る:
            sid = x["_シート"]
            if 口.版を読む(sid) != x["_版"]:
                raise 戻せない(f"「{x['元の名']}」が案を読んだ後に変わった（もう一度 --戻す で読み直す）")
            足す = [t for t, w in x["タブ"].items() if w.get("足す")]
            if 足す:
                口.タブを足す(sid, 足す)
                数[x["元の名"]]["タブを足す"] += len(足す)
            格子 = 口.格子を読む(sid)
            for t, w in x["タブ"].items():
                if w["式"]:
                    口.式を書く(sid, t, w["式"])
                    数[x["元の名"]]["式を書く"] += 1
                    continue
                行, 列 = 格子.get(t, (0, 0))
                要る = [drive口.要る格子(セル, v) for セル, v in w["書く"]]
                r = max([a for a, _ in 要る] + [w["控えの大きさ"][0]])
                c = max([b for _, b in 要る] + [w["控えの大きさ"][1]])
                if r > 行 or c > 列:
                    口.格子を広げる(sid, t, max(r, 行), max(c, 列))
                for セル, v in w["書く"]:
                    _書く(口, sid, t, セル, v)
                    数[x["元の名"]]["書いた塊"] += 1
            for t, w in x["移しが作ったタブ"].items():
                for セル, v in w["書く"]:
                    _書く(口, sid, t, セル, v)
                if w["書く"]:
                    数[x["元の名"]]["空けたタブ"] += 1
        後 = 案を組む(口, 根id, 時を読む(案["時"]), 案["命令"])
        if 書く物が在る(後):
            違う = [f"{y['元の名']}／{t}" for y in 後["物"] for t in list(y["タブ"]) + [
                t for t, w in y["移しが作ったタブ"].items() if w["書く"]]]
            raise 戻せない("戻した後に読み直すと控えと違う: " + "／".join(違う))
    except Exception as e:  # noqa: BLE001 — 書いた所までを記録に残してから止める（訳に id・値を入れない）
        訳 = drive口.訳(e, (戻せない, 置き場の口.引けない))
    記録["状態"] = 記.止まった if 訳 else 記.済んだ
    if 訳:
        記録["止まった"] = 訳
    記.終える(口, fid, 記録, 記録["状態"])
    if 訳:
        raise 戻せない(f"戻す途中で止まった（{訳}）。書いた所までを 9_履歴/{名} に置いた（戻す前の値の控えも 9_履歴）")
    return {"記録": 名, "控え": 控え, "数": 数}
