"""答えの書き戻し — 人の答えの読みと、答えを確かめる門の残り（#470 段 2 の H で書き戻しの道を畳んだ）。

答えは書き先（ルールのタブ・確定した勤怠の日・その月だけの指示・マスタ/社員）へ書き戻さない。人の答えは
11_調べの記録 の 方法＝答え の行（13 列の形・読み書きは 入口/調べの記録.py の タブを読む／タブへ・行の照らしは
芯/調べの記録.py の 行を照らす）で、値は 入口/調べの記録 の `決まった値`／`人に効く行たち` だけが決める。
2_答え を読む道・答えを書き先へ写す道は持たない（足すだけで残さない）。

ここに残す物（ほかの口がまだ呼ぶ）:
  - `_照らしの外の訳`: 書く前の値の門（芯/設定.照らす と 選べる値の 1 か所）。質問と回答の答えを書く照らしが使う。
  - 反映先の字の読み（`反映先の種類`・`台帳のタブ`・`月の字`・`効く月`）と、日の答えの期待勤怠の照らし
    （`期待する勤怠を作る`・`期待した勤怠と合う`・`日の回答の受領版`）・採用の絞り（`反映する行を選ぶ`）。
  - マスタへの手順の形（`_値を書く`・`_行を足す`＝台帳へ書く の手順と同じ形）。
"""
from __future__ import annotations

import hashlib
import importlib.util
import json
import sys
from pathlib import Path
from datetime import date, timedelta

ここ = Path(__file__).resolve().parent
根 = ここ.parent
if str(根) not in sys.path:
    sys.path.insert(0, str(根))


def _読み込む(名: str, path: Path):
    if 名 in sys.modules:
        return sys.modules[名]
    spec = importlib.util.spec_from_file_location(名, path)
    m = importlib.util.module_from_spec(spec)
    sys.modules[名] = m
    spec.loader.exec_module(m)
    return m


from 初期設定 import 設問  # noqa: E402  （普通の import＝手で sys.modules に載せない）
from 芯.字 import 会社の照らし字 as _社字  # noqa: E402  (会社の照らしの正本)
口 = 設問.口   # 型の口（設問が読む物と同じ物）
段の解決 = 設問.段   # その月だけの指示の値を読む正本（変動の数・変動の欄の項目）
書 = _読み込む("月次_台帳へ書く", ここ / "台帳へ書く.py")
from 初期設定 import 質問と回答  # noqa: E402  振り分けの行・設定の形の正本
from 芯 import 設定 as 芯の設定  # noqa: E402  鍵・メタの列の形の正本
from 月次.台帳の形 import 値の字 as _値の字  # noqa: E402  (升の字の読みの正本)
列の字 = 書.列の字

_マスタ = 口.名("マスタ")
# マスタの列の名と頭の正本は型.json の役 マスタ のシート（「名」と「Drive の列の名」）1 か所。ここは引くだけで写さない
_マスタの頭 = 口.Driveの名("マスタ")          # 3_振り分け の 反映先 `マスタ/<タブ>/<列>` の頭
_確定 = 書.日のタブ[1]   # 台帳/確定した勤怠＝日の問いの答えの先（値は振り分けでなく 月次.答えを確定した勤怠へ の行）
照らし = _読み込む("月次_勤怠の照らし", ここ / "勤怠の照らし.py")   # 直した訳の片（`問い:<鍵>`）の読みの正本


def _字(v) -> str:
    return _値の字(v).strip()   # 升の字の読みの正本は 台帳の形.値の字


def _確認範囲の日か(s, r, 月: str) -> bool:
    """確認範囲に日が入るか。年度を支給月へ読み替えない。"""
    if not 質問と回答._範囲の月に当たる(s, 月):
        return False
    if s["段"] == "人" and s["対象"] != _字(r.get("NO")):
        return False
    if s["段"] == "勤務の型" and s["対象"] != _字(r.get("勤務の型")):
        return False
    p = s["適用"]
    if p["単位"] == "日付":
        v = _字(r.get("日付"))
    elif p["単位"] in ("継続", "支給月"):
        v = 月
    else:
        return False
    return bool(v) and p.get("開始", "") <= v <= p.get("終了", "9999-99-99")


_期待勤怠の用途 = "月次/正規に組んだ期待勤怠/v1"


def _期待勤怠の字(v):
    return [json.dumps(v, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False)]


def 日の回答の受領版(答えの行たち, f):
    """日の答えの受領の版 → 字。答えの行（11_調べの記録 の 方法＝答え・`質問と回答.答えの行たち`）のうち、出所の場所＝f の問いの鍵・
    出所の資料＝f の原本の行の 資料の版（受付番号）と原文を結ぶ。1 つに決まらなければ止める。"""
    versions = {hashlib.sha256(_期待勤怠の字({"資料の版": _字(r.get("資料の版")), "原文": _字((r.get("出所") or {}).get("原文"))})[0]
                               .encode()).hexdigest()
                for r in 答えの行たち or () if isinstance(r, dict)
                and _字((r.get("出所") or {}).get("場所")) == f.鍵
                and 質問と回答.原本の参照((r.get("出所") or {}).get("資料")) == 質問と回答.原本の参照(f.原本リンク)}
    if len(versions) != 1:
        raise ValueError("日の回答の受領原本が一意に決まらない")
    return next(iter(versions))


def 期待する勤怠の証が合う(x, 顧客ID, 支給月):
    from 初期設定 import _書く口の証 as 証
    if not isinstance(x, dict) or _社字(x.get("顧客ID")) != _社字(顧客ID) or 月の字(x.get("効く月")) != 月の字(支給月):
        return False
    body = {k: v for k, v in x.items() if k != "期待勤怠の証"}
    return bool(x.get("受領の版")) and 証.合う([x.get("期待勤怠の証")], _期待勤怠の用途, _期待勤怠の字(body))


def 期待する勤怠を作る(振り分けたち, 問いたち, 確定した勤怠, 支給月: str, *, 採用=None, 答えの行たち=None) -> list[dict]:
    """正規の勤怠の返りを、採用した原本と確認範囲へ結ぶ。QA の値から勤務の行を作らない。"""
    if not isinstance(確定した勤怠, dict):
        return []
    日 = 書.形.行たち(確定した勤怠.get(_確定) or ())
    区 = 書.形.行たち(確定した勤怠.get(書.区間のタブ[1]) or ())
    問い = {(_社字(q.顧客ID), q.鍵): q for q in (質問と回答.行で受ける("問い", x) for x in 問いたち or ())}
    out = []
    for f in (質問と回答.行で受ける("振り分け", x) for x in 振り分けたち or ()):
        if not f.原本リンク or 反映先の種類(f.反映先, f.何を)[:2] != ("台帳", _確定):
            continue
        q = 問い.get((_社字(f.顧客ID), f.鍵))
        if q is None:
            continue
        範囲 = (質問と回答.振り分けの確認範囲(f, q) if 採用 is None else
              [x["範囲"] for x in 採用 if x["問いの鍵"] == f.鍵
               and 質問と回答.原本の参照(x["原本リンク"]) == 質問と回答.原本の参照(f.原本リンク)
               and all(_字(getattr(x["振り分け"], k)) == _字(getattr(f, k)) for k in ("対象", "反映先", "何を", "値"))])
        月, _ = 効く月(f, 支給月)
        if not 範囲 or not 月:
            continue
        型付き = [a for a in 確定した勤怠.get("採用した日の答え", ()) if a.get("問いの鍵") == f.鍵
                 and a.get("対象") == f.対象 and 質問と回答.原本の参照(a.get("原本リンク")) == 質問と回答.原本の参照(f.原本リンク)
                 and a.get("型付きの答え")]
        if not 型付き:
            continue  # 最終行の問い印を、別の受領の期待値に付け替えない。
        原本の日 = {d for a in 型付き for d in a.get("日付", ())}
        ds = [r for r in 日 if _字(r.get("NO")) == f.対象 and 月の字(r.get("支給月")) == 月
              and f.鍵 in 照らし.直した訳の問いの鍵たち(_字(r.get(書.形.直した訳の列)))
              and _字(r.get("日付")) in 原本の日 and any(_確認範囲の日か(s, r, 月) for s in 範囲)]
        if not ds:
            continue
        日付 = {_字(r.get("日付")) for r in ds}
        bs = [r for r in 区 if _字(r.get("NO")) == f.対象 and 月の字(r.get("支給月")) == 月
              and _字(r.get("日付")) in 日付]
        item = {"問いの鍵": f.鍵, "原本リンク": f.原本リンク, "対象": f.対象, "効く月": 月,
                    "反映先": f.反映先, "何を": f.何を, "値": f.値, "確認範囲": 範囲,
                    "適用する確認範囲": f.適用する確認範囲, "型付きの答え": 型付き, "日": ds, "区間": bs}
        if 答えの行たち is not None:
            from 初期設定 import _書く口の証 as 証
            item.update({"顧客ID": f.顧客ID, "受領の版": 日の回答の受領版(答えの行たち, f)})
            item["期待勤怠の証"] = 証.出す(_期待勤怠の用途, _期待勤怠の字(item))
        out.append(item)
    return out


def 期待した勤怠と合う(f, 実物たち: dict, 支給月: str = "") -> bool:
    """新しい受領の反映は、その原本から組んだ日・区間の実値で照らす。旧問い印だけでは合わない。"""
    f = 質問と回答.行で受ける("振り分け", f)
    月, _ = 効く月(f, 支給月)
    if not f.原本リンク or not 月 or f.対象 in ("", "会社"):
        return False
    候補 = [r for r in (実物たち or {}).get("期待する勤怠", ()) if isinstance(r, dict)
          and r.get("問いの鍵") == f.鍵 and r.get("対象") == f.対象 and 月の字(r.get("効く月")) == 月
          and 質問と回答.原本の参照(r.get("原本リンク")) == 質問と回答.原本の参照(f.原本リンク)
          and 質問と回答.確認範囲の字(r.get("適用する確認範囲")) == 質問と回答.確認範囲の字(f.適用する確認範囲)
          and all(_字(r.get(k)) == _字(getattr(f, k)) for k in ("反映先", "何を", "値"))]
    if len(候補) != 1:
        return False
    p = 候補[0]
    照 = _読み込む("月次_勤怠の照らし", ここ / "勤怠の照らし.py")
    try:
        範囲 = 質問と回答.確認範囲を読む(p.get("確認範囲"))
        台帳 = _台帳を型の名へ(((実物たち.get("会社") or {}).get(f.顧客ID) or {}).get("台帳")) or {}
        if not 範囲 or _確定 not in 台帳 or 書.区間のタブ[1] not in 台帳:
            return False
        ds, bs = 照.行に(p.get("日") or (), _確定), 照.行に(p.get("区間") or (), 書.区間のタブ[1])
        実日, 実区 = 照.行に(台帳[_確定], _確定), 照.行に(台帳[書.区間のタブ[1]], 書.区間のタブ[1])
        if not ds or any(_字(r.get("NO")) != f.対象 or 月の字(r.get("支給月")) != 月
                         or _字(r.get("読み取りの確かめ")) != "確認済"
                         or not any(_確認範囲の日か(s, r, 月) for s in 範囲) for r in ds):
            return False
        for s in 範囲:
            if s["適用"]["単位"] == "日付":
                p日 = s["適用"]
                始, 終 = date.fromisoformat(p日["開始"]), date.fromisoformat(p日.get("終了", p日["開始"]))
                在る = {_字(r.get("日付")) for r in ds if _確認範囲の日か(s, r, 月)}
                if any((始 + timedelta(days=i)).isoformat() not in 在る for i in range((終 - 始).days + 1)):
                    return False
        def 鍵(r, 区間=False):
            cs = (*照.日の鍵の列, *(('区間の番号',) if 区間 else ()))
            if any(not _字(r.get(c)) for c in cs):
                raise ValueError("確定勤怠の鍵が空")
            return (_社字(r.get("会社")), *(_字(r.get(c)) for c in cs if c != "会社"))
        日鍵 = {鍵(r) for r in ds}
        if len(日鍵) != len(ds) or any(鍵(r) not in 日鍵 for r in bs):
            return False
        実日 = [r for r in 実日 if 鍵(r) in 日鍵]
        実区 = [r for r in 実区 if 鍵(r) in 日鍵]
        def 同じ(予定, 実, 区間=False):
            前 = {鍵(r, 区間): r for r in 予定}
            後 = {鍵(r, 区間): r for r in 実}
            if len(前) != len(予定) or len(後) != len(実) or set(前) != set(後):
                return False
            列 = 照.区間の列 if 区間 else 照.日の列
            return all(all(_字(r.get(c)) == _字(後[k].get(c)) for c in 列 if c not in 照.比べない列)
                       for k, r in 前.items())
        return 同じ(ds, 実日) and 同じ(bs, 実区, True)
    except (ValueError, KeyError, TypeError, AttributeError):
        return False


def 反映する行を選ぶ(表, 顧客ID: str, 支給月: str = "", *, 読戻し=False, 確認範囲=None) -> dict:
    """同じ採用解決で書戻しと読戻しを絞る。旧行の現物照合は残し、訂正の影響を先に止める。"""
    表 = 質問と回答.表で受ける(表)
    解 = 質問と回答.採用を解く(表, 顧客ID, 確認範囲=確認範囲, 支給月=支給月)
    問い = {q.鍵: q for q in 表.問いたち if _社字(q.顧客ID) == _社字(顧客ID)}
    選んだ = [*解["採用"], *解["起きた時"], *解["確認済み"]]
    戻す, 使わない = [], list(解["使わない"])
    答えた = {_字((r.get("出所") or {}).get("場所")) for r in 質問と回答.答えの行たち(表)}   # 答えの行（調べの記録 方法＝答え）の問いの鍵

    def 同じ(f, x):
        g = x["振り分け"]
        return all(_字(getattr(f, k)) == _字(getattr(g, k)) for k in ("鍵", "顧客ID", "対象", "反映先", "何を", "値", "効く月")) \
            and (not f.原本リンク or 質問と回答.原本の参照(f.原本リンク) == 質問と回答.原本の参照(g.原本リンク))

    for f in 表.振り分けたち:
        if _社字(f.顧客ID) != _社字(顧客ID) or f.反映済み or f.選択肢:
            continue
        q = 問い.get(f.鍵)
        fs = 質問と回答.振り分けの確認範囲(f, q) if q is not None else []
        if 確認範囲 is not None and not any(質問と回答.確認範囲が重なる(a, b, 支給月=支給月) for a in fs
                                                   for b in 質問と回答.確認範囲を読む(確認範囲)):
            continue
        止まる = [u for u in 解["未解決"] if not u.get("適用待ち") and (
            any(質問と回答.確認範囲が重なる(s, u["範囲"], 支給月=支給月) for s in fs)
            or (not fs and u["問いの鍵"] == f.鍵))]
        # 原本の無い旧行だけは、現物照合の契約を維持する。受領参照の欠けだけで昔の一致を取り消さない。
        if 読戻し and not f.原本リンク and not (q and q.確認範囲) and f.鍵 not in 答えた:
            止まる = [u for u in 止まる if not (u.get("参照不備") and u["問いの鍵"] == f.鍵)]
        if 止まる:
            使わない.append({"振り分け": f, "訳": "／".join(dict.fromkeys(u["訳"] for u in 止まる))})
            continue
        # 範囲を持たない旧い「反映しない」の行も 採用を解く が確認済み（範囲 None）にする＝選んだ の中で照らす（写しを持たない）
        if any(同じ(f, x) for x in 選んだ) or (読戻し and not f.原本リンク):
            戻す.append(f)  # 元の実行を保つ（解決した原本リンクで 前の行 のガードを書き換えない）
        else:
            使わない.append({"振り分け": f, "訳": "今回の原本・確認範囲で採用する実振り分けではない"})
    return {"振り分け": 戻す, "採用": 選んだ, "未解決": 解["未解決"], "使わない": 使わない}


def _値を書く(ファイル, タブ, 行番号: int, 行: list) -> dict:
    return {"する": "値を書く", "ファイル": ファイル, "タブ": タブ, "範囲": f"A{行番号}:{列の字(len(行))}{行番号}",
            "値": [list(行)], "書き方": 口.字のまま}


def _行を足す(ファイル, タブ, 行: dict) -> dict:
    """足す行は名の行（{列の名: 値}）だけ（書く手順を当てる が在る見出しへ名で置く＝見出しの並びに頼らない）。"""
    return {"する": "行を足す", "ファイル": ファイル, "タブ": タブ, "値": [dict(行)], "書き方": 口.字のまま}


反映しない = "反映しない"
ルールのタブたち = 質問と回答.ルールのタブたち
勤怠の日の書き先 = "確定した勤怠の日"   # 振り分けの 書き先 の名
_台帳の反映先 = {勤怠の日の書き先: _確定, "その月だけの指示": "その月だけの指示"}
反映先の種たち = (*ルールのタブたち, *_台帳の反映先, 反映しない)


def 反映先の種類(字, 何を="") -> tuple[str, str, str]:
    """反映先の字 → (種, タブ, 字に埋まった何を)。種は 反映先の種たち か 知らない（前の版の `作業のルール.md` や `事務所待ち` の行も 知らない＝形の崩れで止める）。
    マスタの頭は 3_振り分け の型の 1 つの形 `マスタ/<タブ>/<列>`（Drive の本の名＝型.json の役 マスタ のシートの「名」）だけ。
    前の 1_質問 の形 `2_マスタ/…`（道具の内の名）は受けない＝知らない で止める（2 つの頭を受けると列の名の正本が 2 つになる）。
    `マスタ/<タブ>/<列>` の列は 3 つ目に返す（何を が空の行の補い）。今のマスタの型に無いタブ・段の表の型に無い列を指す マスタ の字も 知らない（`質問と回答.マスタの列の外の訳`）。
    列は反映先に埋まった列と 何を の両方で照らす（読む側＝止まりを集める と書く側＝書き戻し が同じこの 1 か所で決める）。
    形が崩れていても止めない（知らない で返す）。"""
    s = _字(字)
    if s == 反映しない:
        return 反映しない, "", ""
    if タブ := 設問.段.口.振り分けのルールのタブ(s):   # 裸の名も `マスタ/<ルールのタブ>[/<項目>]` も同じ口で読む
        埋 = "/".join(s.split("/")[2:]).strip()
        if 埋 and 何を and 埋 != _字(何を).strip():
            return "知らない", "", ""   # 反映先に埋まった項目と 何を が食い違う＝どの行か言えない（黙って書かない）
        return "ルール", タブ, 埋
    if s in _台帳の反映先:
        return "台帳", _台帳の反映先[s], ""
    片 = [p.strip() for p in s.split("/")]
    if 片[0] == _マスタの頭 and len(片) >= 2 and 片[1]:
        if 質問と回答.マスタの列の外の訳(s, 何を):   # 型に無いタブ・段の表の型に無い列（前の列の名）＝形の崩れで止める
            return "知らない", "", ""
        return "マスタ", 片[1], "/".join(片[2:])
    if 片[0] == "台帳" and len(片) >= 2 and 片[1]:
        return "台帳", 片[1], "/".join(片[2:])
    return "知らない", "", ""


def 台帳のタブ(名) -> str | None:
    """台帳のタブの名（型.json の台帳のタブの「タブ」か Drive の名＝同じタブの「名」・例 4_直した勤怠（日））→ 型の「タブ」。知らない名は None。
    照らす（質問と回答）と同じく型.json の 1 か所から引く（番号を写さない）。"""
    n = _字(名).strip()
    return next((t["タブ"] for t in 口.シートの型("台帳")["タブ"] if n in (t["タブ"], t.get("名"))), None)


def _台帳を型の名へ(台帳: dict | None) -> dict | None:
    """渡された年の台帳 {タブ: 格子} の鍵を型の「タブ」へそろえる（Drive の番号つきの名で渡されても同じタブ）。知らない名は鍵のまま。"""
    if 台帳 is None:
        return None
    return {(台帳のタブ(t) or t): g for t, g in 台帳.items()}


def 月の字(v) -> str:
    """支給月の字（`段の解決.月にそろえる` の読める形＝`YYYY-MM`・`YYYY.MM支給`・`YYYY年M月支給` など）→ `YYYY-MM`。
    読めなければ ''（止めない）。読みは正本の 1 か所（照らすと同じ）。"""
    m = 段の解決.月にそろえる(_字(v))
    return m.replace(".", "-") if m else ""


def _属(x, 名: str, 既定=""):
    return x.get(名, 既定) if isinstance(x, dict) else getattr(x, 名, 既定)


def 効く月(r, 支給月: str) -> tuple[str, bool]:
    """振り分けの行 r の値が効く月 → (月 YYYY-MM, 答えが効く月を言ったか)。答えが言わなければ 支給月。
    反映先（マスタ/会社・社員・型の列・人ごとの支給控除）のどれへ書く時もこの 1 つで決める（人ごとの支給控除 の 適用開始 もこれ）。"""
    言った = 月の字(_属(r, "効く月"))
    return (言った or 月の字(支給月)), bool(言った)


_型の列 = "勤務の型"   # マスタの勤務の型のタブの名＝ルールのタブの 段 の名（型の値は 段＝勤務の型・対象＝型の名 の行だけ）


def _照らしの外の訳(項目: str, v: str, 型名: str = "") -> str:
    """書く前の値の門（計算が読む時と同じ 芯/設定.照らす と 選べる値〔#739 `質問と回答._選べる値の外の訳`〕の 1 か所）→ 止める訳
    （"" は通った）。値は `段の解決.セルを読む`（計算が読む形）へ直してから、表の 読む所 ごとに照らす。外れたら何も書かない
    （計算が仮にする値・選べる値の外の値をマスタへ置かない）。直す道は問いを確認ページで出し直す 1 本。"""
    外 = []
    try:
        e = 芯の設定.名を確かめる(項目)
    except 芯の設定.表に無い名:
        e = None   # 芯が読まない項目（設定の表に無い）＝芯の照らしは無い（形の訳 と選べる値だけ）
    if e is not None:
        try:
            x = 段の解決.セルを読む(項目, v)
        except 段の解決.読めないセル as err:
            外.append(err.訳)
        else:
            値たち = {_型の列: {型名: {項目: x}}} if 型名 else {項目: x}
            for 所 in e.get("読む所") or ():
                外 += [w.文() for w in 芯の設定.照らす(値たち, 所)[1]]
    if t := 質問と回答._選べる値の外の訳(項目, v):
        外.append(t)
    if not 外:
        return ""
    return (f"値が芯の照らしを通らない（{'・'.join(dict.fromkeys(外))}）＝何も書かない。"
            f"答えを直すには問いを確認ページで出し直し（設問.まとめる → 確認ページ.新しい問いを書く）、届いた答えで書く")
