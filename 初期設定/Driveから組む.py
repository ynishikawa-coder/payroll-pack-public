#!/usr/bin/env python3
"""Driveから組む — 会社を始める・決まりを集める の 必ず の入力を事務所の Drive から読んで組み、
初期設定/始める.py の 始める か 初期設定/決まりを集める.py の 集める を呼ぶ 1 つの命令（殻が入力を手で組まない）。

使い方:
  python3 初期設定/Driveから組む.py {始める|集める} --会社 <呼び名か顧客ID> --組 <組> --最初の支給月 <YYYY.MM支給>
      [--担当の組 <組>] [--当てる --印 <印>] [--根 <id>] [--鍵の変数名 GOOGLE_DRIVE_SA_JSON] [--代理の人の変数名 <変数名>]  < 足す.json

- 標準入力の JSON（無ければ {}）は 決まりを集める.入力たち の 要る=任意 の物だけ（会社の値・人・勤務の型 など。
  書類から読んだ値は窓が渡す）。必ず の物と知らない名は渡さない（渡せば止める＝必ず はここが Drive の正本から組む）。
- 組む 必ず の物（何が必ずかの正本は 決まりを集める.入力たち。ここで組めない 必ず の名がそこに増えたら組まずに止める）:
  - 会社・組・最初の支給月＝引数。
  - 会社の一覧・置き場・事務所＝管理表の 会社・置き場・既定 のタブ。事務所のルール＝事務所の根の 事務所のルール.md の本文。
  - 既にある＝質問と回答 の全部のタブ（本が無ければ空）。
  - 支給控除の項目・対応表＝会社が会社の一覧に在ればマスタのその会社の行（無ければ []）。
- 会社が在れば、足すに無い 勤務の型・人 もマスタ（勤務の型・社員）から足す。マスタ「会社」に値の在る会社は 始める で止め
  （在る会社の決まりは 集める で照らす）、集める では マスタ「会社」の 項目→今の値 を 会社の値 として渡す（足すの 会社の値 が先）。
- --組 が会社の一覧の組と違えば止める。
- --担当の組（1 つの組だけを受け持つ窓が渡す）: 渡した組とその会社の組がそれと違えば答えずに止める（exit 3）。そして
  ほかの組の物は数と鍵だけを渡す（会社の一覧の呼び名は「（ほかの組の会社・<顧客ID>）」・置き場は 顧客ID の列だけ・
  既にある はほかの組の問いを鍵だけの空の行・答えは自分の組だけの鍵の物・振り分けは自分の組の物）＝答えと止めた訳に
  ほかの組の会社の名と回答が出る道が無い。読む所で止まった時（部品が無い・管理表のタブが無い など）は「合わない」と
  言わず、段と赤の型だけ（`drive口.訳`。中身＝名前・値は出さない）を言って exit 2（3 は組が合わない時だけ）。
- 始める の答えが 0 で --担当の組 が無い時は、答えに 当てる案（顧客ID・印・足す物の数と名。id は出さない）を添える
  （作り方の正本は 初期設定/始めた会社を当てる.py）。--当てる --印 <その印> で事務所の根へ当て（会社の一覧の行・置き場の
  フォルダ・台帳・決まりの md・管理表の置き場）、答えに 当てた（数）を添える。印が無いか違う・当てられない時は書かずに exit 2。
  --当てる は 始める だけ・--担当の組 と一緒に渡せない（使い方の誤り）。
- 根の id は --根 か環境の変数 PAYROLL_OFFICE_ROOT_ID。鍵は環境の変数の名で受ける（値は受けない・出さない）。訳から id の形は伏せる。
- 標準出力は 始める・集める の答えの JSON（必ず の欠けは {"止める": true, "止めた訳": [...]}）。Drive へ書くのは --当てる の時だけ。
exit: 64＝使い方の誤り／0＝答えた（--当てる なら当てた）／2＝止めた（必ず の欠け・答えが 止める・読めない・当てない）／
3＝担当の組と合わない（答えを出さない）。
"""
from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path

ここ = Path(__file__).resolve().parent
根の場所 = ここ.parent
if str(根の場所) not in sys.path:
    sys.path.insert(0, str(根の場所))
import 口の引数  # noqa: E402  (使い方の誤りは終わりの値 64)

import drive口  # noqa: E402
from drive口 import 置き場 as 置  # noqa: E402
from 初期設定 import 型の口  # noqa: E402
from 初期設定 import 質問と回答 as 問答  # noqa: E402
from 芯.字 import 会社の照らし字 as j, 同じ会社か  # noqa: E402
from 出口.出す import 伏せる  # noqa: E402  訳から id を伏せる正本
from 初期設定 import 始めた会社を当てる as 当てる口  # noqa: E402

口たち = ("始める", "集める")
# ここが Drive の正本から組む 必ず の名（何を必ずとするかの正本は 決まりを集める.入力たち。そこにここに無い 必ず の名が
# 増えたら組まずに止める＝黙って欠けたまま渡さない）
組める = ("会社", "組", "最初の支給月", "会社の一覧", "置き場", "事務所", "事務所のルール", "既にある", "支給控除の項目", "対応表")
担当と合わない = 3


def _読み込む(名: str, path: Path):
    if 名 in sys.modules:
        return sys.modules[名]
    spec = importlib.util.spec_from_file_location(名, path)
    m = importlib.util.module_from_spec(spec)
    sys.modules[名] = m
    spec.loader.exec_module(m)
    return m


class _止める(Exception):
    """組まずに止める（訳は人に見せる字）。"""


class _断る(Exception):
    """担当の組と合わない（訳を出さない）。"""


def _表(格子: list, タブ: str) -> list[dict]:
    return 型の口.登録の表を読む(格子, タブ)[0] if 格子 else []


def _仕切る(担当: str, 一覧: list[dict], 置き場の格子: list, 既にある):
    """1 つの組だけを受け持つ窓へ: ほかの組の物を数と鍵だけにする → (会社の一覧, 置き場の格子, 既にある)。"""
    鍵 = 型の口.顧客IDの列()
    自分 = {j(r[鍵]) for r in 一覧 if j(r.get("組")) == 担当}
    会社の一覧 = [[r["会社"] if j(r[鍵]) in 自分 else f"（ほかの組の会社・{r[鍵]}）", r[鍵]] for r in 一覧]
    置き場の行 = _表(置き場の格子, "置き場")
    置き場の格子 = [[鍵], *([r.get(鍵, "")] for r in 置き場の行)] if 置き場の行 else []
    if 既にある:
        既にある = 問答.ほかの組は鍵だけ(既にある, 自分)
    return 会社の一覧, 置き場の格子, 既にある


def 組む(口, 根: str, 口名: str, 引数: dict, 足す: dict, 担当: str | None = None) -> dict:
    """Drive から 必ず の入力を組む → 入力（始める・集める へ渡す dict）。止める時は _止める、担当と合わなければ _断る。"""
    集め = _読み込む("決まりを集める", ここ / "決まりを集める.py")
    必ず = {x["名"] for x in 集め.入力たち if x["要る"] == "必ず"}
    任意 = {x["名"] for x in 集め.入力たち if x["要る"] == "任意"}
    if 必ず - set(組める):
        raise _止める("決まりを集める の 必ず の入力にここで組めない物が在る（" + "・".join(sorted(必ず - set(組める)))
                    + "）＝初期設定/Driveから組む.py の 組める と組み方を足す")
    if set(足す) - 任意:   # 渡せるのは 任意 だけ（必ず はここが組む・渡さない 物と知らない名も通さない＝既定で止める）
        raise _止める("標準入力で渡せるのは 決まりを集める.入力たち の 任意 だけ: " + "・".join(sorted(set(足す) - 任意)))
    if 担当 is not None and j(引数["組"]) != 担当:
        raise _断る()

    物 = 置.事務所の物(口, 根)
    設定 = 型の口.名(置.設定の役)
    sid = 物[型の口.Driveの名(置.設定の役)]
    タブたち = 口.タブを並べる(sid)
    格子 = {t: 置.タブを読む(口, sid, 設定, t, タブたち) for t in ("置き場", "会社", "既定")}
    鍵 = 型の口.顧客IDの列()
    一覧 = _表(格子["会社"], "会社")
    ルール = 型の口.Driveの名("事務所のルール")
    if ルール not in 物:
        raise _止める(f"事務所の根 に「{ルール}」が無い")
    既にある = []
    if 問答.ファイル() in 物:
        qid = 物[問答.ファイル()]
        名たち = 口.タブを並べる(qid)
        既にある = 問答.読む(dict(zip(名たち, drive口.まとめて読む(口, qid, [drive口.範囲(n) for n in 名たち]))))
    会社の一覧, 置き場の格子 = [[r["会社"], r[鍵]] for r in 一覧], 格子["置き場"]
    if 担当 is not None:
        会社の一覧, 置き場の格子, 既にある = _仕切る(担当, 一覧, 置き場の格子, 既にある)
    入力 = {**足す, "会社": 引数["会社"], "組": 引数["組"], "最初の支給月": 引数["最初の支給月"],
          "会社の一覧": 会社の一覧, "置き場": 置き場の格子, "事務所": 格子["既定"],
          "事務所のルール": 口.字を読む(物[ルール]), "既にある": 既にある, "支給控除の項目": [], "対応表": []}
    if j(引数["会社"]) and any(同じ会社か(引数["会社"], r[鍵]) or 同じ会社か(引数["会社"], r["会社"]) for r in 一覧):
        oki = 置.会社の置き場(口, 根, 引数["会社"])
        if 担当 is not None and j(oki.get("組")) != 担当:
            raise _断る()
        if j(oki.get("組")) != j(引数["組"]):
            raise _止める(f"--組 が会社の一覧の組と違う（{鍵}「{oki['顧客ID']}」）")
        入力["会社"] = oki["会社"]

        def マ(t):
            return 置.マスタを読む(口, oki, t)
        入力["支給控除の項目"], 入力["対応表"] = マ("支給控除の項目"), マ("対応表")
        for 名, t in (("勤務の型", "勤務の型"), ("人", "社員")):
            if 名 not in 足す:
                入力[名] = マ(t)
        会社の行 = マ("会社")
        if 会社の行:
            if 口名 == "始める":
                raise _止める(f"{鍵}「{oki['顧客ID']}」はマスタ「会社」に値が在る（始める は新しい会社だけ＝在る会社の決まりは 集める で照らす）")
            # セルの字はそのまま渡す（字を dict に直さない＝読むのは決まりを集める）。窓が書類から渡した値が先
            入力["会社の値"] = {**{str(r.get("項目", "")).strip(): r.get("今の値") for r in 会社の行
                                 if str(r.get("項目", "")).strip() and str(r.get("今の値", "")).strip()},
                              **(足す.get("会社の値") or {})}
    return 入力


def 答える(口名: str, 入力: dict) -> tuple[int, dict]:
    """組んだ入力 → (code, 答え)。必ず の欠けは止める。"""
    集め = _読み込む("決まりを集める", ここ / "決まりを集める.py")
    欠け = 集め.入力の欠け(入力)
    if 欠け:
        return 2, {"止める": True, "止めた訳": 欠け}
    if 口名 == "始める":
        out = _読み込む("初期設定_始める", ここ / "始める.py").始める(入力)
    else:
        out = 集め.集める(入力)
    return (2 if isinstance(out, dict) and out.get("止める") else 0), out


def main(argv: list[str] | None = None) -> int:
    ap = 口の引数.引数の読み(description="会社を始める・決まりを集める の 必ず の入力を Drive から組んで呼ぶ")
    ap.add_argument("口", choices=口たち)
    ap.add_argument("--会社", required=True)
    ap.add_argument("--組", required=True)
    ap.add_argument("--最初の支給月", required=True)
    ap.add_argument("--担当の組", help="この組だけを受け持つ窓が渡す（ほかの組の物を数と鍵だけにし、合わなければ exit 3）")
    ap.add_argument("--当てる", action="store_true", help="始める の答えを事務所の根へ当てる（--印 に乾いた回しの印を渡す）")
    ap.add_argument("--印", help="乾いた回しの答えの 当てる案.印")
    ap.add_argument("--根")
    ap.add_argument("--鍵の変数名", default=drive口.鍵の変数名の既定)
    ap.add_argument("--代理の人の変数名", help="代わりの人（委任）の宛名が入った環境の変数の名（値は渡さない）")
    a = ap.parse_args(argv)
    if a.当てる and (a.口 != "始める" or a.担当の組 is not None):
        ap.error("--当てる は 始める だけ・--担当の組 と一緒に渡せない")
    if a.印 is not None and not a.当てる:
        ap.error("--印 は --当てる と一緒に渡す")

    def 出す(code, out):
        print(json.dumps(out, ensure_ascii=False, default=str))
        return code

    def 止める(訳):
        return 出す(2, {"止める": True, "止めた訳": 伏せる([訳])})

    担当 = None if a.担当の組 is None else j(a.担当の組)
    if 担当 is not None and not 担当:
        return 止める("--担当の組 が空")
    try:
        足す = json.loads(sys.stdin.read() or "{}")
    except ValueError:
        return 止める("標準入力が JSON で読めない")
    if not isinstance(足す, dict):
        return 止める("標準入力は JSON の物（{…}）で渡す")
    try:
        根 = 置.根を受け取る(a.根)
    except 置.引けない as e:
        return 止める(f"根: {e}")
    引数 = {"会社": a.会社, "組": a.組, "最初の支給月": a.最初の支給月}
    段 = "Drive を開く"
    try:
        口 = drive口.開く(鍵の変数名=a.鍵の変数名, 代理の人の変数名=a.代理の人の変数名)
        段 = "Drive から組む"
        入力 = 組む(口, 根, a.口, 引数, 足す, 担当)
    except _断る:
        print("担当の組と合わない・引けない（答えを出さずに止めた）", file=sys.stderr)
        return 担当と合わない
    except _止める as e:
        return 止める(str(e))
    except Exception as e:  # noqa: BLE001  読めない＝組まない（担当の窓には段と型だけ＝ほかの組の名と値を出さない）
        if 担当 is not None:
            return 止める(f"{段} で止まった: {drive口.訳(e)}")
        return 止める(f"Drive を読む所で止まった: {type(e).__name__}: {e}")
    code, out = 答える(a.口, 入力)
    if code != 0 or a.口 != "始める" or 担当 is not None:
        return 出す(code, out)
    try:
        案 = 当てる口.案を組む(口, 根, out)
        out["当てる案"] = 当てる口.見せる(案)
        if a.当てる:
            out["当てた"] = 当てる口.当てる(口, 根, out, a.印)
    except 当てる口.止める as e:
        訳 = 伏せる([f"当てない: {e}"])
        if not a.当てる:   # 乾いた回しは答えを返し、当てられない訳を添える
            out["当てる案"] = {"当てない訳": 訳}
            return 出す(code, out)
        return 出す(2, {**out, "止める": True, "止めた訳": 訳})
    except Exception as e:  # noqa: BLE001  当てる途中の Drive の誤り＝済んだにしない
        return 出す(2, {**out, "止める": True, "止めた訳": 伏せる([f"当てる所で止まった: {type(e).__name__}: {e}"])})
    return 出す(code, out)


if __name__ == "__main__":
    sys.exit(main())
