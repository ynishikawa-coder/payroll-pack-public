#!/usr/bin/env python3
"""流し込む — LLM が作った並びを、会社のマスタと年の台帳（台帳_<支給年>）のタブへ字のまま（RAW）書き、書いた所を取り出して同じ字か見る 1 つの命令。
中身では断らない。書いた直後に、締めた人を開く（マスタと確定した勤怠の替わり）と、勤怠の検品を自分で行う。
不合格は止めずに 書き直して で返す。支払済みの月（平均賃金の元の 記録の元＝計算）と、そのタブが無いか読めないときは、
書く前に止めて 1 セルも書かない（締めた人は開かない。タブが無いことを未払いとみなさない）。docs/設計/流し込みと検品.md §4.1・§5.2。

使い方:
  python3 月次/流し込む.py --会社 <顧客ID> [--根 <id>] [--鍵の変数名 GOOGLE_DRIVE_SA_JSON] [--代理の人の変数名 <変数名>] < 並び.json

- 標準入力: {"並び": [ {"タブ","ID","列","値","問いの番号"?} | {"タブ","行","問いの番号"?} , … ]}（形は 月次/流し込み.py の頭）。
  値の字が空（空白だけも）の行は 問いの番号 が要る。無い行は 書けなかった になり、その行は書かない（後から検品しない）。
- 書く: その ID の行が在ればそのセル・無ければ後ろに行を足す。もう同じ字ならそのセルは書かない。
  書く前に読んだ値と今の値を比べ、違えば書かない（別の窓が書いた＝読み直して打ち直す）。書く窓の札は drive口.開く が持つ。
  台帳のタブの行は支給月の年の台帳へ書く。その年の台帳が無ければ会社の根に型のタブ全部（見出しだけ）で作り、
  管理表「置き場」へ足してから書く（年の台帳の引き継ぎ＝流し込みと検品.md §5.1）。在る台帳に型のタブが欠けていれば
  型の名でタブを足し見出しだけを書く（在るタブは触らない）。
- 返り: {"流し込んだ", "会社", "書いたセル", "足した行", "同じだった", "入った字が違う": [{タブ（台帳は 台帳_<年>/タブ）, セル, 渡した字, 入った字}],
         "書けなかった": [{何番目, タブ, 行の ID, 列, 訳}], "道具の都合": [訳…],
         "替わった行": [{タブ, 年（マスタは null）, 行: {内の列: 値}}]（値が本当に替わった行の書いた後の形）,
         "締め直す人": [{NO, 支給月}]（この命令が 開いた にした人。別の口は要らない）,
         "書き直して": [{人, タブ, 行の ID, 列, 値, 段, 訳, 書き方, 書き直して}]（勤怠の検品。在っても止めない）,
         "検品が走らなかった": "" か訳（検品が例外で走らなかった時だけ。道具の都合には入れない）}
  書けなかった＝置き場の誤り（タブ・列・ID の列が無い・ID の行が 2 つ・同じセルへ違う値）と、問いの番号の無い空欄。
  空欄以外は中身を理由に断らない。問いの番号はセルへ足さない。
- 根の id は --根 か環境の変数 PAYROLL_OFFICE_ROOT_ID。サービスアカウントの認証情報は環境の変数の名で受ける（値は受けない・出さない）。

exit: 64＝使い方の誤り（入力が JSON でない等）／0＝書けた（書けなかった行・書き直して・検品が走らなかったが在っても 0。数と字を見る）／
      2＝書く側の道具の都合（別の窓が書いている・書く前に値が変わった・上限・途中まで書いた）か置き場が引けない。
      検品が走れなかったことは終わりの値を 2 にしない（書いた内容を失敗に見せない）。
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ここ = Path(__file__).resolve().parent
根の場所 = ここ.parent
if str(根の場所) not in sys.path:
    sys.path.insert(0, str(根の場所))
import 口の引数  # noqa: E402
import drive口  # noqa: E402
from drive口.根を伏せる import idの形を伏せる as 伏せる  # noqa: E402
from 初期設定 import 型の口  # noqa: E402


def _並びを受ける(字: str) -> list:
    d = json.loads(字)
    if not isinstance(d, dict) or not isinstance(d.get("並び"), list):
        raise ValueError("標準入力は {\"並び\": [...]} の JSON")
    return d["並び"]


def main(argv: list[str] | None = None, 入力: str | None = None) -> int:
    ap = 口の引数.引数の読み(description="並びを字のまま流し込む（書いた直後に締め直しと勤怠の検品。不合格は止めない）")
    ap.add_argument("--会社", required=True)
    ap.add_argument("--根")
    ap.add_argument("--鍵の変数名", default=drive口.鍵の変数名の既定)
    ap.add_argument("--代理の人の変数名", help="代わりの人（委任）の宛名が入った環境の変数の名（値は渡さない）")
    a = ap.parse_args(argv)

    def 出す(code, out):
        print(json.dumps(out, ensure_ascii=False, indent=1))
        return code

    try:
        並び = _並びを受ける(sys.stdin.read() if 入力 is None else 入力)
    except ValueError as e:   # JSONDecodeError も ValueError
        return 出す(64, {"流し込んだ": False, "赤": [f"入力: {e}"]})

    from drive口 import 置き場 as 置
    from 月次 import 流し込み
    段 = "根を受け取る"
    try:
        根 = 置.根を受け取る(a.根)
        段 = "Drive を開く"
        口 = drive口.開く(鍵の変数名=a.鍵の変数名, 代理の人の変数名=a.代理の人の変数名)
        段 = "会社を引く"
        会社の置き場 = 置.会社の置き場(口, 根, a.会社)
        段 = "タブを読む"
        場たち = list(流し込み.場たち(並び))
        if any(年 is not None and 型の口.台帳の名(年) not in 会社の置き場 for _, 年 in 場たち):
            作った = [_台帳を作る(口, 会社の置き場, 年) for 年 in dict.fromkeys(年 for _, 年 in 場たち if 年 is not None)
                    if 型の口.台帳の名(年) not in 会社の置き場]
            段 = "台帳を置き場へ登録する"
            _置き場へ足す(口, 根, 会社の置き場, 作った)
            会社の置き場 = 置.会社の置き場(口, 根, a.会社)
        code, out = 実行(口, 会社の置き場, 並び)
    except Exception as e:  # noqa: BLE001  置き場が引けない＝流し込みの行は何も書いていない
        return 出す(2, {"流し込んだ": False, "赤": 伏せる([f"{段} で止まった: {type(e).__name__}: {e}"])})
    return 出す(code, out)


def 実行(口, 会社の置き場, 並び) -> tuple[int, dict]:
    """開いた Drive と会社の置き場へ並びを書く。年の台帳が無ければ main が先に作る。返りは (終わりの値, 中身)。印字しない。"""
    from 月次 import 流し込み
    場たち = list(流し込み.場たち(並び))
    if 訳 := _平均賃金のタブが無ければ止める(口, 会社の置き場, 場たち):
        return 2, _書かずに止める(会社の置き場, 訳)
    格子たち, シートid, タブの名 = {}, {}, {}
    在る: dict[str, list[str]] = {}
    for p in 場たち:
        sid, 名 = _場を引く(口, 会社の置き場, p, 在る)
        シートid[p], タブの名[p] = sid, 名
        格子たち[p] = 口.表を読む(sid, drive口.範囲(名))
    if 訳 := _支払済みなら書かない(口, 会社の置き場, 並び, 格子たち):
        return 2, _書かずに止める(会社の置き場, 訳)
    組 = 流し込み.組む(並び, 格子たち, 会社の置き場["顧客ID"])
    道具の都合: list[str] = []
    渡した: list[tuple] = []          # (場, 行, 列, 字)＝読み直して比べるセル
    書いたセル = 足した行 = 0
    替わった: list[dict] = []       # 書けた本の値が替わった行（締めた人を開く口へ渡す）
    for sid in dict.fromkeys(シートid[p] for p in list(組["書く"]) + list(組["足す"])):
        書く, 前の値, ここで渡した = [], [], []
        広げる: dict[str, tuple[int, int]] = {}
        この本の場 = [p for p in 場たち if シートid[p] == sid]
        for p in この本の場:
            名 = タブの名[p]
            for n, c, v, 前 in 組["書く"].get(p, []):
                書く.append((drive口.範囲(名, f"{drive口.列の字(c)}{n}"), [[v]]))
                前の値.append([[前]] if 前 else [])
                ここで渡した.append((p, n, c, v))
            行たち = 組["足す"].get(p, [])
            if 行たち:
                始め = len(格子たち[p]) + 1
                幅 = len(格子たち[p][0])
                書く.append((drive口.範囲(名, f"A{始め}:{drive口.列の字(幅)}{始め + len(行たち) - 1}"), 行たち))
                前の値.append([])
                広げる[名] = (始め + len(行たち) - 1, 幅)
                ここで渡した += [(p, 始め + k, j + 1, v) for k, r in enumerate(行たち) for j, v in enumerate(r)]
        try:
            if 広げる:
                大きさ = 口.格子を読む(sid)
                for 名, (行, 列) in 広げる.items():
                    今の行, 今の列 = 大きさ.get(名, (0, 0))
                    if 行 > 今の行 or 列 > 今の列:
                        口.格子を広げる(sid, 名, max(行, 今の行), max(列, 今の列))
            口.表へまとめて書く(sid, 書く, 前の値=前の値)
        except Exception as e:  # noqa: BLE001  道具の都合はそのとおりの言葉で返す（中身の誤りではない）
            道具の都合.append(_都合の言葉(e))
        else:
            替わった += [{"タブ": p[0], "年": p[1], "行": r} for p in この本の場 for r in 組["替わった行"].get(p, [])]
            書いたセル += sum(len(組["書く"].get(p, [])) for p in この本の場)
            足した行 += sum(len(組["足す"].get(p, [])) for p in この本の場)
        渡した += ここで渡した

    違う = []
    if 渡した:   # 書けたか書けなかったかに関わらず、書いた所を取り出して渡した字と比べる
        try:
            範囲たち = [drive口.範囲(タブの名[p], f"{drive口.列の字(c)}{n}") for p, n, c, _ in 渡した]
            読んだ = []
            for sid in dict.fromkeys(シートid[p] for p, *_ in 渡した):
                idx = [i for i, (p, *_) in enumerate(渡した) if シートid[p] == sid]
                格 = drive口.まとめて読む(口, sid, [範囲たち[i] for i in idx])
                読んだ += [(i, (g[0][0] if g and g[0] else "")) for i, g in zip(idx, 格)]
            字 = [s for _, s in sorted(読んだ)]
            違う = 流し込み.比べる([(_場の字(p), n, c, v) for p, n, c, v in 渡した], ["" if s is None else str(s) for s in 字])
        except Exception as e:  # noqa: BLE001
            道具の都合.append("書いた所を取り出せない: " + _都合の言葉(e))
    開いた = _締めを開く(口, 会社の置き場, 替わった, 道具の都合) if 替わった else []
    書き直して, 走らない = _勤怠の書き直して(口, 会社の置き場, 並び, 格子たち, 組, シートid, タブの名)
    code, 分け = 終わりを組む(道具の都合, 書き直して, 走らない)
    out = {**分け, "会社": 会社の置き場.get("会社"), "書いたセル": 書いたセル, "足した行": 足した行,
           "同じだった": 組["同じだった"], "入った字が違う": 違う, "書けなかった": 組["書けなかった"],
           "道具の都合": 伏せる(道具の都合), "替わった行": 替わった, "締め直す人": 開いた}
    return code, out


def _書かずに止める(会社の置き場, 訳: str) -> dict:
    """支払済みの月へは 1 セルも書かない。締めた人は開かない。"""
    return {"流し込んだ": False, "会社": 会社の置き場.get("会社"), "書いたセル": 0, "足した行": 0,
            "同じだった": 0, "入った字が違う": [], "書けなかった": [], "道具の都合": [訳],
            "替わった行": [], "締め直す人": [], "書き直して": [], "検品が走らなかった": ""}


def _平均賃金のタブが無ければ止める(口, 会社の置き場, 場たち) -> str:
    """年の台帳へ書く前に、平均賃金の元のタブが在るかだけを見る。無ければ訳。タブは足さない。見出しも書かない。

    並びがそのタブを含むかどうかは見ない。台帳が無いときも書かない（main が先に台帳を起こしたあとではタブごと在る）。"""
    from 月次 import 台帳の形 as 形
    年たち = []
    for _タブ, 年 in 場たち:
        if 年 is not None and 年 not in 年たち:
            年たち.append(年)
    if not 年たち:
        return ""
    for 年 in 年たち:
        台帳 = 型の口.台帳の名(年)
        sid = 会社の置き場.get(台帳)
        if not sid:
            return f"{台帳} が無い。平均賃金の元が読めないので書かない"
        try:
            在る = 口.タブを並べる(sid)
        except Exception:  # noqa: BLE001  読めなければ未払いとみなさず、何も足さず止める
            return f"{台帳} のタブが読めない。支払済みか照らせないので書かない"
        if 形.在るタブの名("平均賃金の元", 在る) not in 在る:
            return f"{台帳} に平均賃金の元のタブが無い。支払済みか照らせないので書かない。タブは足さない"
    return ""


def _支払済みなら書かない(口, 会社の置き場, 並び, 格子たち) -> str:
    """年の台帳へ書く月の平均賃金の元を、並びの外のタブでも読んで支払済みを照らす。読めなければ書かない。"""
    from 月次 import 台帳の形 as 形
    from 月次 import 流し込み
    年たち = []
    for x in 並び:
        if not isinstance(x, dict):
            continue
        p, _訳 = 流し込み.場(x)
        if p and p[1] is not None and p[1] not in 年たち:
            年たち.append(p[1])
    if not 年たち:
        return ""
    年の表 = {}
    for 年 in 年たち:
        鍵 = ("平均賃金の元", 年)
        if 鍵 in 格子たち:
            年の表[年] = 格子たち[鍵]
            continue
        sid = 会社の置き場.get(型の口.台帳の名(年))
        if not sid:
            年の表[年] = []   # 台帳が無い＝計算の行は置けない。見出しが無いので書かない側へ倒す
            continue
        try:
            在る = 口.タブを並べる(sid)
            名 = 形.在るタブの名("平均賃金の元", 在る)
            年の表[年] = 口.表を読む(sid, drive口.範囲(名)) if 名 in 在る else None
        except Exception:  # noqa: BLE001  読めなければ未払いとみなさず書かない
            return f"台帳_{年} の平均賃金の元が読めない。支払済みか照らせないので書かない"
    return 流し込み.並びの支払済み(並び, 年の表, [会社の置き場.get("会社"), 会社の置き場.get("顧客ID")])


def 終わりを組む(道具の都合, 書き直して, 検品が走らなかった: str) -> tuple[int, dict]:
    """書けたかどうかと検品の結果を分ける。

    終わりの値は書いた結果だけ（道具の都合が在れば 2、無ければ 0）。
    検品の不合格は 書き直して。検品が例外で走らなかった訳は 検品が走らなかった。
    どちらも道具の都合にも終わりの値にも入れない（書いた内容を失敗に見せない）。"""
    return (2 if 道具の都合 else 0), {
        "流し込んだ": not bool(道具の都合),
        "書き直して": list(書き直して),
        "検品が走らなかった": 検品が走らなかった,
    }


def _場の字(p) -> str:
    t, 年 = p
    return t if 年 is None else f"{型の口.台帳の名(年)}/{t}"


def _場を引く(口, 会社の置き場, p, 在る) -> tuple[str, str]:
    """場（タブ, 年|None）→ (シートの id, Drive のタブの名)。年の台帳に型のタブが欠けていれば足して見出しを書く。"""
    from drive口 import 置き場 as 置
    from 月次 import 台帳の形 as 形
    t, 年 = p
    if 年 is None:
        シート = 型の口.名("マスタ")
        本 = 型の口.タブの本(シート, t)
        if 本 not in 会社の置き場:
            raise 置.引けない(f"事務所の根 に「{本}」が無い")
        sid = 会社の置き場[本]
        名たち = 在る.setdefault(sid, 口.タブを並べる(sid))
        名 = 型の口.タブの名(シート, t)
        if 名 not in 名たち:
            raise 置.引けない(f"{本} に「{名}」タブが無い")
        return sid, 名
    sid = 会社の置き場[型の口.台帳の名(年)]
    名たち = 在る.setdefault(sid, 口.タブを並べる(sid))
    名 = 形.在るタブの名(t, 名たち)
    if 名 not in 名たち:   # 前の版の形の台帳（型のタブが欠けた）＝型の名でタブを足し見出しだけを書く（在るタブは触らない）
        if t == "平均賃金の元":
            raise 置.引けない(f"台帳_{年} に平均賃金の元のタブが無い。支払済みか照らせないので足さない")
        名 = 形.Driveのタブの名(t)
        口.タブを足す(sid, [名])
        _見出しを書く(口, sid, 名, 形.見出し(t))
        名たち.append(名)
    elif not 口.表を読む(sid, drive口.範囲(名, "1:1")):   # 足した後で見出しを書く前に止まった空のタブ
        _見出しを書く(口, sid, 名, 形.見出し(t))
    return sid, 名


def _見出しを書く(口, sid, 名, 見出し) -> None:
    if len(見出し) > drive口.新しいタブの格子[1]:
        口.格子を広げる(sid, 名, 1, len(見出し))
    口.表へ書く(sid, drive口.範囲(名, "A1"), [list(見出し)])


def _台帳を作る(口, 会社の置き場, 年: int) -> dict:
    """会社の根に 台帳_<年> を型のタブ全部（見出しだけ）で作る → 置き場の行の値（行は流し込みで書く＝ここは型の空のタブだけ）。"""
    from 月次 import 台帳の形 as 形
    from 月次 import 流し込み
    名たち = [形.Driveのタブの名(k) for k in 流し込み.台帳のタブたち()]
    名 = 型の口.台帳の名(年)
    sid = 口.シートを作る(会社の置き場["会社の根"], 名, 名たち)
    for k, t in zip(流し込み.台帳のタブたち(), 名たち):
        _見出しを書く(口, sid, t, 形.見出し(k))
    return {型の口.顧客IDの列(): 会社の置き場["顧客ID"], "会社": 会社の置き場["会社"], "組": 会社の置き場["組"], "物": 名, "ID": sid}


def _置き場へ足す(口, 根, 会社の置き場, 値) -> None:
    """作った年の台帳を管理表「置き場」へ足す（始めた会社を当てる と同じ 書く手順を当てる の「行を足す」）。"""
    from drive口 import 置き場 as 置
    from 月次 import 書く手順を当てる
    物 = 置.事務所の物(口, 根)
    code, out = 書く手順を当てる.当てる(口, 物, {"手順": [{"する": "行を足す", "ファイル": 型の口.道("事務所", 型の口.管理表の役),
                                               "タブ": 型の口.タブの名(型の口.管理表の役, "置き場"), "値": 値}]})
    if code != 0:
        raise 置.引けない("作った台帳を管理表「置き場」へ足せない（書く手順を当てる が "
                        f"{code} で止めた）: " + "／".join(map(str, out.get("赤") or [])))


def _都合の言葉(e: BaseException) -> str:
    from drive口.書く窓の札 import 札が取れない
    if isinstance(e, 札が取れない):
        return "別の窓が書いている最中（書く窓の札が取れない）＝その窓が終わってから打ち直す"
    if isinstance(e, drive口.版が違う):
        return "書く前に値が変わっていた（読んだ後に別の手が書いた）＝何も書いていない。打ち直す（読み直して組み直す）"
    if isinstance(e, drive口.途中まで書いた):
        return f"途中まで書いた（{e.塊の数} 塊のうち {e.済んだ数} 塊を書いた）＝打ち直す（書けた所は 同じだった になる）"
    if isinstance(e, drive口.上限):
        return f"Sheets の上限に当たった（{e}）＝間を置いて打ち直す"
    if isinstance(e, drive口.読み直しが違う):
        return "書いた後に読み直した値が渡した字と違う（入った字が違う の行を見る）"
    return f"{type(e).__name__}: {e}"


_勤怠のタブ = ("読んだままの勤怠", "読んだままの勤怠の区間", "確定した勤怠", "確定した勤怠の区間")


def _締めを開く(口, 会社の置き場, 替わった, 道具の都合) -> list:
    """替わった行（マスタと確定した勤怠）で締めた人を 開いた にする。別の口は呼ばない。"""
    from 月次 import 台帳へ書く, 書く手順を当てる, 締めの関所
    from 月次 import 台帳の形 as 形
    手順, 開いた = [], []
    for キー, sid in list(会社の置き場.items()):
        if not (isinstance(キー, str) and キー.startswith("台帳_") and キー[len("台帳_"):].isdigit()):
            continue
        try:
            在る = 口.タブを並べる(sid)
            名 = 形.在るタブの名(締めの関所.締めのタブ, 在る)
            if 名 not in 在る:
                continue
            格子 = 口.表を読む(sid, drive口.範囲(名))
        except Exception as e:  # noqa: BLE001
            道具の都合.append("締まった勤怠を読めない: " + _都合の言葉(e))
            continue
        結果 = 台帳へ書く.流し込みで替わった人を開く(
            替わった, 会社=会社の置き場.get("会社") or "", 顧客ID=会社の置き場.get("顧客ID"),
            今の台帳={締めの関所.締めのタブ: 格子}, 台帳の名=キー)
        手順 += 結果.get("書く手順") or []
        開いた += 結果.get("締め直す人") or []
    if not 手順:
        return 開いた
    try:
        code, out = 書く手順を当てる.当てる(口, 会社の置き場, {"書く手順": 手順})
    except Exception as e:  # noqa: BLE001
        道具の都合.append("締め直しを書けない: " + _都合の言葉(e))
        return []
    if code:
        道具の都合.append("締め直しを書けない: " + "／".join(map(str, out.get("赤") or ["書く手順を当てるが止めた"])))
        return []
    return 開いた


def _格子を進める(格子, 書く, 足す):
    """読む前の格子に、この回の書く・足すを足した格子（検品は書いた後の形を見る）。"""
    if not 格子:
        return 格子
    幅 = len(格子[0])
    g = [list(r) + [""] * max(0, 幅 - len(r)) for r in 格子]
    for n, c, v, _ in 書く or ():
        while len(g) < n:
            g.append([""] * 幅)
        行 = list(g[n - 1]) + [""] * max(0, c - len(g[n - 1]))
        行[c - 1] = v
        g[n - 1] = 行
    for 行 in 足す or ():
        g.append(list(行))
    return g


def _勤怠の書き直して(口, 会社の置き場, 並び, 格子たち, 組, シートid, タブの名) -> tuple[list, str]:
    """勤怠のタブを書いた月を検品し、(書き直して, 検品が走らなかった) を返す。

    例外は道具の都合に入れない。走らなかった訳だけを 2 つ目に返す（空なら走った）。"""
    from 月次 import 流し込み
    from 月次.勤怠の検品 import 勤怠の検品
    from 芯 import 支給月の字
    場の月 = []
    for x in 並び:
        if not isinstance(x, dict) or x.get("タブ") not in (*_勤怠のタブ, "印字の合計", "日付の無い要確認"):
            continue
        p, 訳 = 流し込み.場(x)
        if p is None:
            continue
        元 = x.get("行") if isinstance(x.get("行"), dict) else x.get("ID")
        月 = 支給月の字.そろえる((元 or {}).get("支給月"), "中") if isinstance(元, dict) else None
        if 月:
            場の月.append((p, 月))
    try:
        勤怠 = _検品の月(口, 会社の置き場, 並び, 場の月, 格子たち, 組, シートid, タブの名) if 場の月 else []
        return 勤怠 + _平均賃金の書き直して(並び), ""
    except Exception as e:  # noqa: BLE001  書いた後。失敗に見せず、検品が走らなかったことだけ返す
        return [], "検品が走らなかった: " + _都合の言葉(e)


def _平均賃金の書き直して(並び) -> list:
    """並びの平均賃金の元を検品する。不合格は書き直して。止めない。"""
    from 入口.移行 import 平均賃金の数の誤り
    from 月次 import 検品
    from 月次.勤怠の検品 import 書き直しての行
    from 月次 import 台帳の形 as 形
    行 = [x["行"] for x in 並び if isinstance(x, dict) and x.get("タブ") == "平均賃金の元" and isinstance(x.get("行"), dict)]
    if not 行:
        return []
    誤り = 平均賃金の数の誤り(行, 形.見出し("平均賃金の元"))
    return [書き直しての行(検品._行("", "平均賃金の元", "", "", "", "移行", e, "明細の数を書いて流し込み直す")) for e in 誤り]


def _検品の月(口, 会社の置き場, 並び, 場の月, 格子たち, 組, シートid, タブの名) -> list:
    from 月次 import 台帳の形 as 形
    from 月次.勤怠の検品 import 勤怠の検品, 行を要する資料
    from 入口 import 移行 as 移行の入口
    from 芯.字 import 同じ会社か
    会社 = 会社の置き場.get("会社") or ""
    顧客 = 会社の置き場.get("顧客ID") or ""
    月たち = sorted({月 for _, 月 in 場の月})
    書いた = {}
    for p in {p for p, _ in 場の月}:
        書いた[p] = _格子を進める(格子たち.get(p) or [[]], 組["書く"].get(p), 組["足す"].get(p))
    出 = []
    for 月 in 月たち:
        年 = int(月[:4])
        格子 = {}
        for タブ in _勤怠のタブ:
            p = (タブ, 年)
            if p in 書いた and 書いた[p] and 書いた[p] != [[]]:
                格子[タブ] = 書いた[p]
                continue
            if p in シートid:
                格子[タブ] = 口.表を読む(シートid[p], drive口.範囲(タブの名[p]))
            else:
                sid = 会社の置き場.get(型の口.台帳の名(年))
                if not sid:
                    格子[タブ] = []
                    continue
                在る = 口.タブを並べる(sid)
                名 = 形.在るタブの名(タブ, 在る)
                格子[タブ] = 口.表を読む(sid, drive口.範囲(名)) if 名 in 在る else []
        if ("確定した勤怠", 年) in 格子たち:
            書く前 = 格子たち[("確定した勤怠", 年)]
        else:
            書く前 = 格子.get("確定した勤怠") or []
        移行 = any(同じ会社か(r.get("会社"), 会社) or 同じ会社か(r.get("会社"), 顧客)
                  for r in 形.行たち(書く前)
                  if 支給月の字_同じ(r.get("支給月"), 月) and str(r.get("原本の種別") or "").strip() == 移行の入口.移行
                  and not 形.外したか(r))
        渡した = {}
        for タブ in (形.日のタブ[0], 形.日のタブ[1]):
            行 = _並びの渡した(並び, タブ, 月, 会社)
            if 行 is not None:
                渡した[タブ] = 行
        社員 = _社員を読む(口, 会社の置き場)
        印字, 日付, 資料, リンク = _照らしを読む(口, 会社の置き場, 月)
        出 += 勤怠の検品(*( _月の行(格子.get(t), 会社, 顧客, 月) for t in _勤怠のタブ),
                      印字の合計=印字, 日付の無い要確認=日付, 届いた資料=資料,
                      社員=社員, 原本のリンク=リンク, 渡した日=渡した or None,
                      会社名=会社, 支給月=月, 移行の月=移行 and bool(渡した))
    return 出


def 支給月の字_同じ(a, 月: str) -> bool:
    from 芯 import 支給月の字
    return bool(支給月の字.同じ月か(a, 月))


def _月の行(表, 会社, 顧客, 月):
    from 月次 import 台帳の形 as 形
    from 芯.字 import 同じ会社か
    出 = []
    for r in 形.行たち(表 or []):
        if not (同じ会社か(r.get("会社"), 会社) or 同じ会社か(r.get("会社"), 顧客)):
            continue
        if not 支給月の字_同じ(r.get("支給月"), 月):
            continue
        出.append({**r, "会社": 会社 or r.get("会社")})
    return 出


def _並びの渡した(並び, タブ, 月, 会社):
    """この月の並びにそのタブが在れば、渡した日の行。無ければ None（前の回の日は見ない）。"""
    from 芯 import 支給月の字
    行, 在る = [], False
    for x in 並び:
        if not isinstance(x, dict) or x.get("タブ") != タブ:
            continue
        元 = x.get("行") if isinstance(x.get("行"), dict) else x.get("ID")
        if not isinstance(元, dict) or not 支給月の字.同じ月か(元.get("支給月"), 月):
            continue
        在る = True
        if 元.get("NO") and 元.get("日付"):
            行.append({"会社": 会社, "支給月": 月, "NO": 元.get("NO"), "日付": 元.get("日付")})
    return 行 if 在る else None


def _社員を読む(口, 会社の置き場):
    from drive口 import 置き場 as 置
    try:
        return 置.マスタを読む(口, 会社の置き場, "社員")
    except Exception:  # noqa: BLE001
        return None


def _照らしを読む(口, 会社の置き場, 月):
    """印字の合計・日付の無い要確認・届いた資料・原本のリンク。読めない所は None（その照らしを飛ばす）。"""
    from 月次 import 組んだ原本の印字 as 印字
    try:
        元 = 印字.照らしの元(口, 会社の置き場, 月)
    except Exception:  # noqa: BLE001
        元 = {"印字の合計": None, "日付の無い要確認": []}
    資料, リンク = None, None
    try:
        from 月次 import 書く手順を当てる
        from 出口 import 出す as 出す口
        from 月次.勤怠の検品 import 行を要する資料
        届 = 書く手順を当てる._月の物(口, 会社の置き場, 月).get(型の口.名("届いた物"))
        たち = 出す口._原本のfileたち(口, 届) if 届 else []
        資料 = 行を要する資料(f.get("name") for f in たち)
        リンク = {f["name"]: 口.リンク(f["id"]) for f in たち if f.get("name") and f.get("id")}
    except Exception:  # noqa: BLE001
        資料, リンク = None, None
    return 元.get("印字の合計"), 元.get("日付の無い要確認") or [], 資料, リンク


if __name__ == "__main__":
    sys.exit(main())
