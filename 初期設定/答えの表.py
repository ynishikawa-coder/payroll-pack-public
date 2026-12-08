"""答えの表: 質問と回答 の 2 タブ（1_問い・2_答え）を読み、計算で出す値（開いた問い・採る行・止まる人・反映済み）を出す 1 か所。

正本は docs/設計/答えの表.md。列に持たない値（状態・反映済み・仕事）はここで毎回出す（§0 決まり 1）。
本 = {タブの名: 格子} … 質問と回答.読む・呼ぶ が 入力["表"] で受けるのと同じ形（タブの名は 1_問い・2_答え の Drive の名か役の名
問い・答え）。格子は見出しの行＋値の行の list の list（行は {見出し: 値} の dict でもよい）。
反映済みか が照らす書き先の実物と 原本だけの問い が照らす答えの原本の並びも、同じ 本 に足して渡す:
- 書き先の実物: 本[<書き先のタブの名>]（例 計算のルール・マスタ/計算のルール・台帳/その月だけの指示）の格子
- 答えの原本: 本["答えの原本"] = [{"リンク": …, "問いの鍵": …, "顧客ID": …}]（Drive の答えの原本の 1 ファイルごと）
"""
from __future__ import annotations

import json
import re
from datetime import date
import sys
from pathlib import Path

ここ = Path(__file__).resolve().parent
if str(ここ.parent) not in sys.path:
    sys.path.insert(0, str(ここ.parent))

from 初期設定 import 型の口 as 口  # noqa: E402
from 芯.字 import 会社の照らし字, 同じ会社か  # noqa: E402

シート = "質問と回答"
問いのタブ = ("1_問い", "問い")
答えのタブ = ("2_答え", "答え")
原本の鍵 = "答えの原本"

# 列の名と並びの正本は型（初期設定/型.json の 質問と回答 の 1_問い・2_答え の「列」）＝ここに写さない
問いの列 = tuple(c["名"] for c in 口.列(口.名("質問と回答"), "問い"))
答えの列 = tuple(c["名"] for c in 口.列(口.名("質問と回答"), "答え"))
採る行の鍵 = ("顧客ID", "対象", "書き先", "何を", "効く月")   # §2 採る行: この 5 つが同じ行の中で選ぶ

反映しない = "反映しない"
未決 = "未決"
全体 = "会社"   # 対象 の 会社（その会社の全員）
台帳の書き先 = {"確定した勤怠の日": "台帳/確定した勤怠", "その月だけの指示": "台帳/その月だけの指示"}
社員の書き先 = "マスタ/社員"   # 社員の事実の列（入社日など日の列だけ）を ただの値 として マスタ/社員 のその人の行に書く
答えの番号の形 = re.compile(r"A\d{6}")


def 書ける書き先() -> list[str]:
    """2_答え の 書き先 に書いてよい字の一覧（答えを書く の照らしと 月次の書き戻し が使う 1 つの正本）。
    並び: ルールのタブ（締めのルール・計算のルール）・台帳（確定した勤怠の日・その月だけの指示）・マスタ/社員（日の列だけ・
    社員の日の列の訳 が照らす）・反映しない・未決。"""
    return [*口.ルールのタブ.values(), *台帳の書き先, 社員の書き先, 反映しない, 未決]


def 社員の日の列() -> tuple[str, ...]:
    """書き先 マスタ/社員 の 何を に書ける列の名: 段の解決.社員の列の名 のうち、型.json の マスタ/社員 で日（YYYY-MM-DD）の列。
    額・型の列（勤務の型・有給の残り・人.区分 など）は入らない＝書けない。"""
    from 初期設定 import 段の解決   # 段の解決 は重い＝使う時に読む
    意味 = {c["名"]: _字(c.get("意味")) for c in 口.列(口.名("マスタ"), "社員")}
    return tuple(n for n in 段の解決.社員の列の名 if 意味.get(n, "").startswith("YYYY-MM-DD"))


def 社員の日の列の訳(対象, 何を, 値) -> str:
    """書き先 マスタ/社員 の 1 行を書けるか → 書ければ ""・書けなければ訳。対象は社員（会社でない）・何を は 社員の日の列・
    値は YYYY-MM-DD の在る日。"""
    対, 何, 値 = (_字(x).strip() for x in (対象, 何を, 値))
    if 対 in ("", 全体):
        return f"書き先 {社員の書き先} の対象は社員（{対 or '空'} は書けない）"
    列たち = 社員の日の列()
    if 何 not in 列たち:
        return f"書き先 {社員の書き先} の 何を {何!r} は書ける日の列（{'・'.join(列たち)}）に無い（額・型の列は書けない）"
    try:
        date.fromisoformat(値)
    except ValueError:
        return f"{何} の値 {値!r} は YYYY-MM-DD の在る日でない"
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", 値):
        return f"{何} の値 {値!r} は YYYY-MM-DD の形でない"
    return ""


# --- 読む ---------------------------------------------------------------------------------------------------------

def _字(v) -> str:
    return "" if v is None else str(v)


def _格子(本: dict, 名たち) -> list:
    for 名 in 名たち:
        if 名 in (本 or {}):
            return (本 or {})[名] or []
    return []


def _行たち(格子, 列たち=None) -> list[dict]:
    """格子 → [{見出し: 値}]。見出しの行は 列たち の名が 1 つでも在る最初の行（無ければ 1 行目）。空の行は飛ばす。"""
    if not 格子:
        return []
    if all(isinstance(r, dict) for r in 格子):
        return [{k: _字(v).strip() for k, v in r.items()} for r in 格子 if any(_字(v).strip() for v in r.values())]
    名たち = set(列たち or ())
    h = next((i for i, r in enumerate(格子) if 名たち & {_字(c).strip() for c in (r or [])}), 0)
    頭 = [_字(c).strip() for c in 格子[h]]
    out = []
    for r in 格子[h + 1:]:
        r = [r.get(c, "") for c in 頭] if isinstance(r, dict) else list(r or [])
        if not any(_字(c).strip() for c in r):
            continue
        out.append({c: (_字(r[i]).strip() if i < len(r) else "") for i, c in enumerate(頭) if c})
    return out


def _そろえる(行: dict, 列たち) -> dict:
    return {c: _字(行.get(c)).strip() for c in 列たち}


def 会社の本(本, 顧客ID: str) -> dict:
    """本を 1 社の本に絞った写し: 1_問い・2_答え・答えの原本 の行のうち 顧客ID がこの会社か空の行だけ（書き先の実物はそのまま）。

    質問と回答は事務所に 1 冊で何社もの行が入る。止まる人・開いている問い・採る行 は渡された本の全部の行を見るので、
    会社ごとの止まりはこれで絞った本で出す（ほかの会社の開いた問いでこの会社を止めない）。顧客ID が空なら止める。"""
    if not 会社の照らし字(顧客ID):
        raise ValueError("会社の本: 顧客ID が空（どの会社の行か絞れない）")

    def この会社(r: dict) -> bool:
        return 同じ会社か(r.get("顧客ID"), 顧客ID, 空も=True)

    out = dict(本 or {})
    for 名たち, 列たち in ((問いのタブ, 問いの列), (答えのタブ, 答えの列)):
        名 = next((n for n in 名たち if n in out), None)
        if 名 is not None:
            out[名] = [dict(r) for r in _行たち(out[名], 列たち) if この会社(r)]
    if 原本の鍵 in out:
        out[原本の鍵] = [f for f in out[原本の鍵] or () if この会社(f)]
    return out


def 問いの行を読む(本) -> list[dict]:
    """1_問い の行（列の名は §1 のまま・無い列は空の字）。"""
    return [_そろえる(r, 問いの列) for r in _行たち(_格子(本, 問いのタブ), 問いの列)]


def 答えの行を読む(本) -> list[dict]:
    """2_答え の行（列の名は §1 のまま・無い列は空の字）。"""
    return [_そろえる(r, 答えの列) for r in _行たち(_格子(本, 答えのタブ), 答えの列)]


def 月の形(v) -> str:
    v = _字(v).strip()
    return (口.支給月の字.そろえる(v, "中") or v) if v else ""


def _確認範囲(q: dict) -> list[dict]:
    v = _字(q.get("確認範囲")).strip()
    if not v:
        return []
    try:
        xs = json.loads(v)
    except ValueError:
        raise ValueError(f"問い {q.get('問いの鍵')} の 確認範囲 が JSON と読めない") from None
    if not isinstance(xs, list) or not all(isinstance(x, dict) for x in xs):
        raise ValueError(f"問い {q.get('問いの鍵')} の 確認範囲 は JSON の配列で持つ")
    return xs


def _範囲の対象(s: dict) -> str:
    段 = _字(s.get("段")).strip()
    対 = _字(s.get("対象")).strip()
    return 全体 if 段 == 全体 or 対 in ("", 全体) else 対


def _範囲が月に当たる(s: dict, 支給月: str) -> bool:
    """確認範囲の 1 つがその支給月に当たるか（単位 支給月 は 開始〜終了・継続 は 開始 以後・日付・年度 は当たるとみなす＝止める側に倒す）。"""
    if not 支給月:
        return True
    適用 = s.get("適用") or {}
    単位 = _字(適用.get("単位")).strip()
    始, 終 = 月の形(適用.get("開始"))[:7], 月の形(適用.get("終了"))[:7]
    if 単位 == "支給月":
        return (not 始 or 始 <= 支給月) and (not 終 or 支給月 <= 終)
    if 単位 == "継続":
        return not 始 or 始[:7] <= 支給月
    return True


# --- 計算で出す値（§2） --------------------------------------------------------------------------------------------

def _採る組(r: dict) -> tuple:
    """採る行の組の鍵。顧客ID は照らし字（前後の空白・全角で別の組に割れない）。"""
    return (会社の照らし字(r.get("顧客ID")), *(_字(r.get(k)).strip() for k in 採る行の鍵[1:]))


def _採る組たち(行たち) -> list[list[dict]]:
    """訂正する番号 に指されていない行を（顧客ID・対象・書き先・何を・効く月）の組に分けた並び。"""
    行たち = list(行たち or [])
    指された = {_字(r.get("訂正する番号")).strip() for r in 行たち} - {""}
    組: dict[tuple, list[dict]] = {}
    for r in 行たち:
        if _字(r.get("答えの番号")).strip() in 指された:
            continue
        組.setdefault(_採る組(r), []).append(r)
    return list(組.values())


def 採る行(行たち) -> list[dict]:
    """同じ（顧客ID・対象・書き先・何を・効く月）の中で、ほかの行の 訂正する番号 に指されていない行。
    2 つ以上残る組は落とさず採らない（どれも採らない）。その組の対象は 止まる人 が「採る行が 2 つ」で止める。"""
    return [rs[0] for rs in _採る組たち(行たち) if len(rs) == 1]


def 採る行が重なる組(行たち) -> list[list[dict]]:
    """採る行が 2 つ以上残る組（止まる人 の訳の元）。"""
    return [rs for rs in _採る組たち(行たち) if len(rs) > 1]


def 有給だけか(書き先, 何を) -> bool:
    """マスタ/社員 の 有給の始め の列だけに効く行（給与の値を変えない・止めるのは有給だけ）。"""
    return _字(書き先).strip() == 社員の書き先 and _字(何を).strip().startswith("有給の始め")


def _問いの候補の行(q: dict) -> list[dict]:
    try:
        前 = json.loads(q.get("前提") or "{}")
    except ValueError:
        return []
    候補 = 前.get("振り分けの候補") if isinstance(前, dict) else None
    if not isinstance(候補, dict):
        return []
    return [r for rs in 候補.values() if isinstance(rs, list) for r in rs if isinstance(r, dict)]


def 開いている問い(本, 支給月: str = "") -> list[dict]:
    """取り下げでなく、確認範囲の対象のうち答えの行（反映しない を含む）が無い物が残る問い（1_問い の行の dict）。
    毎月 の問いは 聞いた支給月 がその支給月の物だけ。確認範囲の空い問いは、その鍵の答えの行が 1 つも無ければ開いている。"""
    月 = 月の形(支給月)
    答え = 答えの行を読む(本)
    out = []
    for q in 問いの行を読む(本):
        if q["取り下げ"]:
            continue
        if 月 and q["月ごと"] == "毎月" and 月の形(q["聞いた支給月"]) not in ("", 月):
            continue
        if _残る対象(q, 答え, 月):
            out.append(q)
    return out


def _残る対象(q: dict, 答え: list[dict], 月: str = "") -> list[str]:
    """問いの確認範囲の対象のうち、答えの行の無い対象（会社 か 社員ID・勤務の型の段は型の名）。"""
    鍵 = q["問いの鍵"]
    行 = [a for a in 答え if a["問いの鍵"] == 鍵
         and (not 会社の照らし字(q["顧客ID"]) or 同じ会社か(a["顧客ID"], q["顧客ID"], 空も=True))]
    範囲 = [s for s in _確認範囲(q) if _範囲が月に当たる(s, 月)]
    if not 範囲:
        return [] if 行 or _確認範囲(q) else [全体]
    答えた = {a["対象"] or 全体 for a in 行}
    out = []
    for s in 範囲:
        対 = _範囲の対象(s)
        if _字(s.get("段")).strip() == "勤務の型":
            if not 行 and 対 not in out:
                out.append(対)
        elif 対 not in 答えた and 対 not in out:
            out.append(対)
    return out


def 原本だけの問い(本) -> list[dict]:
    """答えの原本は在るのに、2_答え にその原本（か その問い）の行が無い物（§0 決まり 3）。
    本["答えの原本"] の 1 ファイルごとに {問いの鍵, 顧客ID, リンク, 確認範囲} を返す（問いの鍵 の無い原本は問いの鍵・確認範囲 が空）。"""
    答え = 答えの行を読む(本)
    書いた原本 = {a["答えの原本へのリンク"] for a in 答え} - {""}
    書いた鍵 = {a["問いの鍵"] for a in 答え} - {""}
    問い = {q["問いの鍵"]: q for q in 問いの行を読む(本)}
    out = []
    for f in _行たち(本.get(原本の鍵) if isinstance(本, dict) else None, ("リンク", "問いの鍵")):
        リンク, 鍵 = _字(f.get("リンク")).strip(), _字(f.get("問いの鍵")).strip()
        if not リンク or リンク in 書いた原本 or (鍵 and 鍵 in 書いた鍵):
            continue
        q = 問い.get(鍵) or {}
        if q.get("取り下げ"):
            continue
        out.append({"問いの鍵": 鍵, "顧客ID": _字(f.get("顧客ID")).strip() or q.get("顧客ID", ""), "リンク": リンク,
                    "確認範囲": q.get("確認範囲", "")})
    return out


def 止まる人(本, 支給月: str = "") -> dict[str, list[dict]]:
    """社員ID（会社の問いは `会社`＝その会社の全員）→ 止める訳の並び。訳は {問いの鍵, 項目, 有給だけ, 何が}。
    項目＝止まる値の 何を（分からなければ空）・有給だけ＝マスタ/社員 の 有給の始め の列だけに効く（給与は止めない）。
    顧客ID ごとに分けたい時は 顧客ID で本を絞って渡す。
    開いている問いの確認範囲の対象・未決 の採る行の対象・採る行が 2 つ残る組の対象・原本はあるのに答えの行が無い問いの対象（§2）。"""
    月 = 月の形(支給月)
    out: dict[str, list[dict]] = {}

    def 足す(誰: str, 鍵: str, 項目: str, 有給: bool, 何が: str) -> None:
        誰 = 誰 or 全体
        訳 = {"問いの鍵": 鍵, "項目": 項目, "有給だけ": bool(有給) and 誰 != 全体, "何が": 何が}
        if 訳 not in out.setdefault(誰, []):
            out[誰].append(訳)

    def 効く(a: dict) -> bool:
        return not 月 or not a["効く月"] or 月の形(a["効く月"]) <= 月

    答え = 答えの行を読む(本)
    for q in 開いている問い(本, 月):
        候補 = _問いの候補の行(q)
        項目たち = {_字(r.get("何を")).strip() for r in 候補} - {""}
        有給 = bool(候補) and all(有給だけか(r.get("書き先") or r.get("反映先"), r.get("何を")) for r in 候補)
        for 対 in _残る対象(q, 答え, 月):
            足す(対, q["問いの鍵"], next(iter(項目たち)) if len(項目たち) == 1 else "", 有給,
                f"問い {q['問いの鍵']} の答えがまだ無い（{q['問いの文'][:40]}）")
    for a in 採る行(答え):
        if a["書き先"] == 未決 and 効く(a):
            足す(a["対象"], a["問いの鍵"], a["何を"], False, f"答え {a['答えの番号']} が 未決（新しい問い {a['値']} の答え待ち）")
    for rs in 採る行が重なる組(答え):
        a = rs[0]
        if not 効く(a):
            continue
        番号 = "・".join(r["答えの番号"] or "（番号なし）" for r in rs)
        足す(a["対象"], a["問いの鍵"], a["何を"], 有給だけか(a["書き先"], a["何を"]),
            f"2_答え の同じ書き先（書き先={a['書き先']}・何を={a['何を']}・効く月={a['効く月'] or '空'}）に採る行が {len(rs)} つ残る"
            f"（{番号}）。通すには、後の行の 訂正する番号 に前の行の 答えの番号 を書く")
    for x in 原本だけの問い(本):
        対象たち = [_範囲の対象(s) for s in _確認範囲(x)] or [全体]
        for 対 in 対象たち:
            足す(対, x["問いの鍵"], "", False, f"答えの原本 {x['リンク']} は在るのに 2_答え に行が無い（問い {x['問いの鍵'] or '無し'}）")
    return out


def 仕事(行: dict) -> str:
    """答えの行 → 止める仕事（締め／計算・決まらなければ空）。何を が項目.json に在ればその 仕事、無ければ書き先から。"""
    何を = _字(行.get("何を")).strip()
    try:
        v = _字(口.項目(何を).get("仕事")).strip()
    except KeyError:
        v = ""
    if v:
        return v
    先 = _字(行.get("書き先")).strip()
    for 仕事の名, タブ in 口.ルールのタブ.items():
        if 先 in (タブ, f"マスタ/{タブ}"):
            return 仕事の名
    return {"確定した勤怠の日": "締め", "その月だけの指示": "計算"}.get(先, "")


def 反映済みか(本, 行: dict) -> bool:
    """書き先の実物の今の値が 値 と同じか（本[<書き先のタブ>] の格子と照らす）。反映しない は書く物が無い＝済。未決 は済でない。
    実物のタブが本に無い・行が選べない・値の列が無い時は済でない（合うと言えない時は全部 済でない）。"""
    先 = _字(行.get("書き先")).strip()
    if 先 == 反映しない:
        return True
    if 先 in ("", 未決):
        return False
    名 = 台帳の書き先.get(先, 先)
    候補 = [名, 名.split("/", 1)[-1], f"マスタ/{名}", f"{口.名('マスタ')}/{名.split('/', 1)[-1]}"]
    格子 = next(((本 or {})[k] for k in 候補 if k in (本 or {})), None)
    行たち = _行たち(格子, ("項目", "値", "今の値", "額"))
    if not 行たち:
        return False
    客, 対, 何を, 値 = (_字(行.get(k)).strip() for k in ("顧客ID", "対象", "何を", "値"))
    月 = 月の形(行.get("効く月"))

    def 合う(r: dict) -> bool:
        if 客 and "顧客ID" in r and not 同じ会社か(r["顧客ID"], 客, 空も=True):
            return False
        if "対象" in r and (r["対象"] or 全体) != (対 or 全体) and not (r.get("段") == 全体 and 対 in ("", 全体)):
            return False
        for 列 in ("NO", "社員ID"):
            if 列 in r and 対 not in ("", 全体) and r[列] != 対:
                return False
        if "項目" in r and r["項目"] != 何を:
            return False
        if 月 and "適用開始" in r and r["適用開始"] and 月の形(r["適用開始"]) != 月:
            return False
        return True

    選んだ = [r for r in 行たち if 合う(r)]
    列 = next((c for c in ("値", "今の値", "額") if 行たち and c in 行たち[0]), 何を)
    return bool(選んだ) and all(r.get(列, "") == 値 for r in 選んだ)
