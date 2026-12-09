"""締めの判断の口（〔口: 締める〕〔口: 締め直す〕が呼ぶ）。置き場を開かない。

締めと計算は別の口。締めの口は 1 人ずつ「締めで足りない物」が空の人だけを 締まった勤怠 の行にし、
足りない物が 1 つでも在る人・足りない物の欄が無い人（読めない＝足りないとみなす）は締めずに止める。
計算の口（月次.月を回す）は 締まった勤怠 で 締めの状態 が「締めた」の人だけを計算へ渡す。
締め直しは理由が要る（理由の空は拒む）。締め直した人は 開いた に戻り、もう一度締めるまで計算へ渡らない。

殻（事務所の側の口）が台帳を読み・書く。何を書くか・止めるかはこの口だけが決める（殻に同じ判断を写さない）。
タブの名は型の 締まった勤怠（Drive の名へは 月次/台帳の名.py が結ぶ）。

  python3 月次/締めの関所.py 締める     < 入力.json   # {"会社","支給月","人たち","締めた日","パックの版","問い"?} → {"赤":[],"書く行","止めた人","会社の問い"}
  python3 月次/締めの関所.py 締め直す   < 入力.json   # {"会社","支給月","NOたち","理由","締まった勤怠"(2 次元)} → {"赤":[],"書く行"}

形の崩れた入力は {"拒む": 訳}・終わりの値 2。判断の赤は {"赤": [...]}・終わりの値 0（殻が赤のまま返す）。
"""
import re
import sys
from pathlib import Path

ここ = Path(__file__).resolve().parent
if str(ここ.parent) not in sys.path:
    sys.path.insert(0, str(ここ.parent))

from 月次.口の入口 import 拒む, 知らない口, 回す  # noqa: E402  拒むの約束（どの崩れも {"拒む"}・終わりの値 2）は入口の 1 つだけ
from 芯.字 import 同じ会社か  # noqa: E402  (会社の照らしの正本)
from 芯.計算 import 勤務の無い理由の答え  # noqa: E402
from 芯 import 支給月の字  # noqa: E402  支給月は殻の字（YYYY.MM支給）で書く・正本は 芯/支給月の字
from 月次.台帳の形 import 締めた0日の理由の列, 締めの列, 締めの必須列  # noqa: E402  締めの列の正本は台帳の形の 1 つ

締めのタブ = "締まった勤怠"
鍵 = ("会社", "支給月", "NO")
締めた = "締めた"
開いた = "開いた"
足りない物の欄 = "締めで足りない物"


def _日か(x) -> bool:
    return isinstance(x, str) and bool(re.fullmatch(r"\d{4}-\d{2}-\d{2}", x))


def _版か(x) -> bool:
    from 出口.版の口 import 版の芯
    芯 = 版の芯(x)
    return bool(芯) and bool(re.fullmatch(r"([+-]\S+)?", x[len(芯):]))


def 締めの問いの宛て(q) -> str:
    """締めの問いの宛ての NO。NO が空・会社 の問いは誰にも結ばない（""＝人を止めない・問いの側に見えたまま）。"""
    if not isinstance(q, dict) or str(q.get("仕事", "")).strip() != "締め":
        return ""
    NO = str(q.get("NO") if q.get("NO") is not None else "").strip()
    return "" if NO == "会社" else NO


def 足りない訳(人: dict, 問い=()) -> list[str]:
    """1 人の締めで足りない物を訳の字にする。空なら締めてよい。欄が無い・形が崩れた人は締めない（その人だけ止める）。
    止めるのは人ごとだけ: 宛ての NO がその人の 締め の問いだけを数える（会社の宛ての問いで全員を止めない）。"""
    xs = 人.get(足りない物の欄)
    if 足りない物の欄 not in 人:
        訳, xs = [f"{足りない物の欄} が読めない（集計が返していない）"], []
    elif not isinstance(xs, list):
        訳, xs = [f"{足りない物の欄} の形が崩れている"], []
    else:
        訳 = []
    for x in xs:
        if isinstance(x, dict):
            訳.append("・".join(str(x.get(k, "")).strip() for k in ("項目", "日", "訳") if str(x.get(k, "")).strip())
                     or "中身の無い足りない物")
        else:
            訳.append(str(x).strip() or "中身の無い足りない物")
    NO = str(人.get("NO", "")).strip()
    for q in 問い or ():
        if NO and 締めの問いの宛て(q) == NO:
            訳.append(f"締めの問いが開いている: {str(q.get('何が', '')).strip() or '（何がの字が無い）'}")
    return 訳


def 締める(会社: str, 支給月: str, 人たち, *, 締めた日: str, パックの版: str, 問い=()) -> dict:
    """足りない物の無い人だけを 締めた の行にする。足りない物の在る人は 止めた人 へ（行を作らない）。

    人たち: [{"NO","氏名", 月の語…, "締めで足りない物": [...]}]。行は 鍵＋氏名＋月の語＋締めの列。
    問い: [{"NO","仕事","何が", "問いの鍵"?, "答えが届いた"?, "聞き直し"?}]。仕事 が 締め の問いの在る人は締めない
    （NO が空・会社 の締めの問いは誰も止めず 会社の問い に返す＝問いの側に見えたまま）。
    締めてよいかを決めるのは足りない物と問いだけ（締める人を選ぶ口は持たない＝止まりの無い人だけを締める）。"""
    if not str(会社 or "").strip() or not str(支給月 or "").strip():
        return {"赤": ["形: 会社 と 支給月 が要る"]}
    if not _日か(締めた日):
        return {"赤": [f"形: 締めた日 は YYYY-MM-DD（{締めた日!r}）"]}
    if not _版か(パックの版):
        return {"赤": [f"形: パックの版 は vX.Y.Z（{パックの版!r}）"]}
    if not isinstance(人たち, list):
        return {"赤": ["形: 人たち は表の列で渡す"]}
    書く, 止めた, 赤 = [], [], []
    見た = set()
    for 人 in 人たち:
        if not isinstance(人, dict) or not str(人.get("NO", "")).strip():
            赤.append(f"形: NO の無い人 {人!r}"[:200])
            continue
        NO = str(人["NO"]).strip()
        if NO in 見た:
            赤.append(f"形: NO {NO} が 2 度ある")
            continue
        見た.add(NO)
        訳 = 足りない訳(人, 問い)
        if 訳:
            止めた.append({"NO": NO, "氏名": str(人.get("氏名", "")), "訳": 訳})
            continue
        行 = {"会社": 会社, "支給月": 支給月の字.殻の字へ(支給月), "NO": NO}
        行.update({k: v for k, v in 人.items() if k not in ("NO", 足りない物の欄, *締めの列)})
        行.update({"締めの状態": 締めた, "締めた日": 締めた日, "締めた時のパックの版": パックの版, "締め直しの理由": ""})
        個人の理由 = str(人.get(締めた0日の理由の列) or "").strip()
        if 個人の理由:
            if 個人の理由 == "分からない" or 個人の理由 not in 勤務の無い理由の答え:
                赤.append(f"形: NO {NO} の {締めた0日の理由の列} が確定していない")
                continue
            行[締めた0日の理由の列] = 個人の理由
        書く.append(行)
    if 赤:
        return {"赤": 赤}
    会社の問い = [q for q in 問い or () if isinstance(q, dict) and str(q.get("仕事", "")).strip() == "締め"
               and not 締めの問いの宛て(q)]
    return {"赤": [], "書く行": 書く, "止めた人": 止めた, "会社の問い": 会社の問い}


def 行たち(表) -> list[dict]:
    """締まった勤怠 の格子（見出しの行つき）→ 行の辞書たち。見出しに鍵と締めの必須列が無ければ拒む（読みの正本）。"""
    if not isinstance(表, list) or not 表 or not isinstance(表[0], list):
        raise 拒む(f"{締めのタブ} の見出しが無い")
    h = [str(x) for x in 表[0]]
    欠け = [c for c in (*鍵, *締めの必須列) if c not in h]
    if 欠け:
        raise 拒む(f"{締めのタブ} の見出しに {'・'.join(欠け)} が無い")
    return [{c: (r[i] if i < len(r) else "") for i, c in enumerate(h)} for r in 表[1:] if isinstance(r, list)]


def _月の字(v) -> str:
    s = str(v if v is not None else "").strip()
    return 支給月の字.そろえる(s, "比べる") or s   # 殻の字（YYYY.MM支給）で書いた行も 中の字 で引ける


def _同じ月(r: dict, 会社: str, 支給月: str) -> bool:
    return 同じ会社か(str(r.get("会社", "")), 会社) and _月の字(r.get("支給月")) == _月の字(支給月)


def 締まった人(締まった勤怠, 会社: str, 支給月: str) -> dict[str, dict]:
    """その会社・支給月で 締めの状態 が 締めた の人 {NO: 行}。同じ NO の行が 2 つ在れば後の行（台帳へ足した順）。"""
    人 = {}
    for r in 行たち(締まった勤怠):
        if _同じ月(r, 会社, 支給月):
            人[str(r["NO"]).strip()] = r
    return {k: v for k, v in 人.items() if str(v.get("締めの状態", "")).strip() == 締めた}


def 締め直す(締まった勤怠, 会社: str, 支給月: str, NOたち, 理由: str) -> dict:
    """締めた人を 開いた に戻す行を返す（理由が要る）。締めていない人は赤。"""
    if not str(理由 or "").strip():
        return {"赤": ["締め直しの理由が空（理由を書いてから締め直す）"]}
    if not isinstance(NOたち, list) or not NOたち:
        return {"赤": ["形: 締め直す NO を 1 つ以上渡す"]}
    今 = 締まった人(締まった勤怠, 会社, 支給月)
    無い = [str(n) for n in NOたち if str(n).strip() not in 今]
    if 無い:
        return {"赤": [f"締めていない人は締め直せない: {'・'.join(無い)}"]}
    書く = []
    for n in NOたち:
        行 = dict(今[str(n).strip()])
        行.update({"締めの状態": 開いた, "締め直しの理由": str(理由).strip()})
        書く.append(行)
    return {"赤": [], "書く行": 書く}


def _口(何: str, x: dict) -> dict:
    if not isinstance(x, dict):
        raise 拒む("入力は JSON の表で渡す")
    if 何 == "締める":
        return 締める(x.get("会社"), x.get("支給月"), x.get("人たち"), 締めた日=x.get("締めた日"),
                     パックの版=x.get("パックの版"), 問い=x.get("問い") or ())
    if 何 == "締め直す":
        return 締め直す(x.get("締まった勤怠"), str(x.get("会社", "")).strip(), str(x.get("支給月", "")).strip(),
                     x.get("NOたち"), x.get("理由"))
    raise 知らない口(f"知らない口: {何}")


if __name__ == "__main__":
    回す(_口, ("締める", "締め直す"))
