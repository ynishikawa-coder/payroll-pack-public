"""実の Google Drive の口（Drive v3・Sheets v4）。google の module はこの file の 開く の中でだけ import する。

呼び方は pixel-office の shell_common.google / core/lib/drive_upload から写した（サービスアカウントの鍵・代理の人・
共有ドライブ込み・表は UNFORMATTED_VALUE で読み字へ直す・書くは RAW）。鍵の値は訳・ログのどこにも出さない。
"""
from __future__ import annotations

import json
import os

from drive口 import Googleの物は読めない, シートは読めない, 上限, 上限で書けない, 同じ中身, 同じ行, 字にする, 範囲, 列の字, 版が違う, 消さない, 開けない, 見つからない, 見出しの幅に揃える

# 求める範囲は drive の 1 つだけ。Sheets v4 の読み書きも drive の範囲で通る。ドメイン全体の委任（代理の人）は
# 求めた範囲が全部許されていないとトークンを断る＝ここに範囲を足すと、drive だけを委任した事務所では全部の命令が開けなくなる。
範囲の許し = ["https://www.googleapis.com/auth/drive"]
読む形 = {"valueRenderOption": "UNFORMATTED_VALUE", "dateTimeRenderOption": "FORMATTED_STRING"}
フォルダのmime = "application/vnd.google-apps.folder"
シートのmime = "application/vnd.google-apps.spreadsheet"
_Googleの物の頭 = "application/vnd.google-apps."   # 中身の bytes を持たない物。書き出し（export）はタブの 1 枚目しか出さない＝読まない・書き換えない
_全部のドライブ = {"supportsAllDrives": True}
_待って打ち直す状態 = (429, 500, 502, 503, 504)   # 打ちすぎ（429）と Google 側の一時の落ち（5xx）


def _つながりの赤か(e: BaseException) -> bool:
    """状態の無い赤のうち、つながりが途中で切れた物（切れた管・相手が閉じた・時間切れ・TLS の赤）か。
    長い命令（写しを作る の 1 時間の打ち続け）では使い回すつながりが切れる事がある＝5xx と同じ一時の落ちとして扱う。
    TLS の赤は型を分けない（途中の終わりも壊れた記録も同じ切れ・証明書の赤も枠の後の 1 回で元の赤を上げる）。"""
    import ssl
    return isinstance(e, (ConnectionError, TimeoutError, ssl.SSLError))
_枠の戻る秒 = 60   # Sheets の 1 分の枠が戻るまでの秒。打ち直しは、最初の赤からこの秒を待った後の 1 回で終える
_待つ上限 = 32   # 秒。1・2・4・8・16・32 と倍に延ばし、上限で頭打ち（倍の待ちが枠の残りを越える時は、枠の残りを待つ）
_呼びの秒 = 30   # Google の頼み 1 つが答えるのを待つ秒（越えれば TimeoutError＝つながりの切れと同じに打ち直し、枠の秒に数える）
_一分の枠 = 50   # Sheets の頼みを同じ鍵で 1 分に打つ数の上限（Google の 60 から 10 を残す。数えるのは同じ機械で同じ鍵を使う口の打ち全部＝並ぶ窓・サブエージェントの打ちも共有の記録で数える。別の機械の打ちは数えない）


class _分の枠:
    """Sheets の頼みの 1 分の枠を数える（直前の 60 秒に 数 を超えないよう前で待たせる）。
    429 を打ち直しで吸う前に、枠に当たらない打ち方にする（並ぶ窓の打ち直しが重なって尽きる穴＝2026-11-29）。
    共有の記録（file の道）を渡せば、打った時刻をその file に錠をかけて書き、同じ file を見るほかの口・ほかの
    process の打ちも合わせて数える（Google の枠は鍵ごと＝窓ごとに数えると、並ぶ窓の和が 60 を越える穴＝2026-11-29）。
    時計と眠るは差し替えられる（試験は本物の時を待たない）。共有の時は時計は壁の時計（process をまたいで比べる）。"""

    def __init__(self, 数: int = _一分の枠, *, 時計=None, 眠る=None, 共有の記録: str | None = None) -> None:
        import time
        self.数 = 数
        self._共有 = 共有の記録
        self._時計 = 時計 or (time.time if 共有の記録 else time.monotonic)
        self._眠る = 眠る or time.sleep
        self._打った: list[float] = []

    def 待つ(self, 書く: bool = False) -> None:   # 書く は _読み書きの枠 と同じ呼び方で受けるだけ（1 つの枠は読みも書きも数える）
        if self._共有:
            self._共有で待つ()
            return
        今 = self._時計()
        self._打った = [t for t in self._打った if 今 - t < 60]
        if len(self._打った) >= self.数:
            待ち = 60 - (今 - self._打った[0])
            if 待ち > 0:
                self._眠る(待ち)
            今 = self._時計()
            self._打った = [t for t in self._打った if 今 - t < 60]
        self._打った.append(今)

    def _共有で待つ(self) -> None:
        """錠の中で読み・数え・書く（錠の中では眠らない＝待つ間にほかの口が数を読める）。枠が空けば打った時刻を足して戻る。"""
        import fcntl
        while True:
            with open(self._共有, "a+", encoding="utf-8") as f:
                fcntl.flock(f, fcntl.LOCK_EX)
                try:
                    f.seek(0)
                    今 = self._時計()
                    打った = []
                    for 行 in f.read().split():
                        try:
                            t = float(行)
                        except ValueError:   # 壊れた行は時刻でない＝数えない（記録は数えるためだけの物）
                            continue
                        if 0 <= 今 - t < 60:
                            打った.append(t)
                    打った.sort()
                    if len(打った) < self.数:
                        打った.append(今)
                        f.seek(0)
                        f.truncate()
                        f.write("".join(f"{t!r}\n" for t in 打った))
                        return
                    待ち = 60 - (今 - 打った[len(打った) - self.数])
                finally:
                    fcntl.flock(f, fcntl.LOCK_UN)
            self._眠る(max(待ち, 0.01))


class _読み書きの枠:
    """Google の 1 分の枠は読み（GET）と書き（POST・PUT・PATCH・DELETE）で別に数える＝読みと書きをそれぞれ 数 まで打つ。
    読みか書きかは _書く頼みか の 1 か所で決め、_実行 が 待つ(書く=…) で渡す。共有の記録は読み・書きで別の file。"""

    def __init__(self, 数: int = _一分の枠, *, 時計=None, 眠る=None, 共有の記録: str | None = None) -> None:
        self.読む = _分の枠(数, 時計=時計, 眠る=眠る, 共有の記録=(共有の記録 + ".読む") if 共有の記録 else None)
        self.書く = _分の枠(数, 時計=時計, 眠る=眠る, 共有の記録=(共有の記録 + ".書く") if 共有の記録 else None)

    def 待つ(self, 書く: bool = False) -> None:
        (self.書く if 書く else self.読む).待つ()


def _書く頼みか(req) -> bool:
    """読みか書きかを決める 1 か所。HTTP の method が GET でなければ書き（values.update・batchUpdate・append・files.create 等）。
    method を持たない頼み（試験の作り物）は読みと数える。"""
    m = getattr(req, "method", None)
    return isinstance(m, str) and m.upper() != "GET"


def 共有の記録の道(鍵: dict) -> str:
    """同じ鍵の口が分け合う 1 分の枠の記録の file の道。名は鍵の持ち主（client_email）の hash＝鍵の値も持ち主の名も出さない。
    置き場は機械の一時の場所（同じ機械の process・窓が見る）。"""
    import hashlib
    import tempfile
    持ち主 = str(鍵.get("client_email") or 鍵.get("client_id") or "")
    if not 持ち主:
        raise 開けない("鍵に持ち主（client_email）が無い＝枠を分け合う記録が決まらない（値は出さない）")
    名 = hashlib.sha256(持ち主.encode("utf-8")).hexdigest()[:16]
    置き場 = os.path.join(tempfile.gettempdir(), "payroll-pack-sheets-waku")
    try:
        os.makedirs(置き場, exist_ok=True)
    except OSError as e:
        raise 開けない(f"枠を分け合う記録の置き場が作れない（{type(e).__name__}）") from None
    return os.path.join(置き場, f"{名}.log")


def _実行(req, *, 眠る=None, 二つできる=False, 書く=False, 枠: _分の枠 | None = None, 乱=None, 数える=None, 時計=None):
    """Google の頼み 1 つを打つ（打ち直しはここ 1 か所だけ＝読む道も書く道もこの関数を通る）。
    枠（Sheets の 1 分の枠）を渡せば、打つ前に毎回 枠.待つ（打ち直しも 1 回と数える）。
    429・5xx と、つながりが途中で切れた赤（_つながりの赤か）は待って打ち直す。待ちは 1, 2, 4, 8, 16, 32 秒の 0.5〜1.5 倍のゆらぎで延ばし、倍の待ちが 1 分の枠の残り
    （最初の赤から _枠の戻る秒 − 待った秒）を越える時は、枠の残り＋0〜1 秒を待つ＝最後の打ちは必ず枠が戻った後
    （待ちの和は数の組み合わせでなく枠の残りから決まる）。枠が戻った後の打ちも赤なら止める。ゆらぎ＝並ぶ窓の打ち直しが
    同じ時に重ならない（乱 は 0〜1 の数を返す・試験で差し替える）。
    赤に Retry-After（Google が言う待つ秒）があれば、倍の待ちとその秒の大きい方を待つ（0・小さい秒でも倍の待ちより短くしない）（別の容器の窓どうしは枠の記録を
    分け合えない＝Google の言う秒に従って額を外さない）。言われた秒が 1 分の枠（_枠の戻る秒）を越える時は待たずに止める
    （429 は 上限／上限で書けない で言われた秒を訳に書く・5xx は元の赤）。秒の数でない Retry-After（日付の形など）は無い物として
    倍の待ちを使う。
    二つできる（2 回届けば 2 つできる・2 行消える頼み＝values.append・files.create・行を消す）は 429 だけ打ち直す（429 は
    当たっていない）。5xx は Google 側で当たったか分からないので打ち直さず上げる（行やファイルが 2 つできる道を作らない）。
    429 の打ち直しが尽きたら、読む頼みは 上限、書く頼み（書く=True）は 上限で書けない（上限の子）で止める＝使う側は止めた訳
    （赤）として返す。どちらもふつうの Exception＝書く流れの中の読み（リンク・読み直し）で尽きても、使う側の `except Exception`
    が書く途中の知らせを残せる。404（無い file・シート・タブ）は drive口.見つからない（KeyError の子・訳に id を入れない）で上げる。
    ほかの赤（403 など）と 5xx の尽きた赤はそのまま上げる（黙って空にしない）。
    数える を渡せば、打つたびに（打ち直し・続きの頁も 1 回と）呼ぶ＝Google へ打った実の数（Googleの口.打った数）の正本はここ。
    答えを待った秒（時間切れ・切れるまで掛かった秒）も 待った に数える＝答えない Google を枠の秒より長く待ち続けない。
    時間切れで尽きたら、何が残ったか（この頼みから後を打っていない・同じ命令を打ち直せば続きから）を言う TimeoutError で止める。"""
    import random
    import time
    眠る = 眠る or time.sleep
    乱 = 乱 or random.random
    時計 = 時計 or time.monotonic
    打ち直す = (429,) if 二つできる else _待って打ち直す状態
    待った = 0.0   # 最初の赤からこの関数が眠った秒（枠の残りを数える）
    i = 0
    while True:
        if 枠 is not None:
            枠.待つ(書く=_書く頼みか(req))
        if 数える is not None:
            数える()
        打ち始め = 時計()
        try:
            return req.execute()
        except Exception as e:  # noqa: BLE001  googleapiclient の HttpError（resp.status を持つ）
            if _つながりの赤か(e):
                待った += max(0.0, 時計() - 打ち始め)   # 答えを待った秒も枠の秒に数える
                # 切れたつながりを捨てる（httplib2 は送る所で切れたつながりを持ち続ける＝次の頼みも同じ赤で落ちる）
                閉じる = getattr(getattr(req, "http", None), "close", None)
                if callable(閉じる):
                    閉じる()
            try:
                状態 = int(getattr(getattr(e, "resp", None), "status", None))
            except (TypeError, ValueError):
                状態 = 0   # 状態の無い赤は打ち直さず上げる（つながりが途中で切れた赤だけは下で 5xx と同じに扱う）
            if 状態 == 404:
                raise 見つからない("Google が 404 を返した（無い file・シート・タブ・訳に id を入れない）") from None
            # つながりの切れは届いたか分からない＝5xx と同じ: 二つできる頼みは打ち直さず上げる
            切れた = 状態 == 0 and not 二つできる and _つながりの赤か(e)
            if 状態 not in 打ち直す and not 切れた:
                raise
            残り = _枠の戻る秒 - 待った
            言われた秒 = _待てと言われた秒(e)
            if 残り <= 0 or (言われた秒 is not None and 言われた秒 > _枠の戻る秒):
                # 1 分の枠が戻った後の打ちも赤＝待っても通らない／Google が枠より長く待てと言った＝この命令の中では待たない
                if 状態 == 429:
                    何 = (f"429 が 1 分の枠が戻った後も続いた（{i + 1} 回打った）" if 残り <= 0 else
                         f"429 で Google が {言われた秒:g} 秒待てと言った（1 分の枠より長い）")
                    何 += ("・同じ鍵で並ぶほかの窓の打ちが止んでから同じ命令を打ち直す" if 残り <= 0 else
                          f"・{言われた秒:g} 秒の後に同じ命令を打ち直す")
                    raise (上限で書けない(何) if 書く else 上限(何)) from None
                if isinstance(e, TimeoutError):
                    raise TimeoutError(f"Google が答えない（{i + 1} 回打って {待った:.0f} 秒・1 回 {_呼びの秒} 秒で時間切れ）"
                                       "・この頼みから後は打っていない＝同じ命令を打ち直せば、済んだ所は飛ばして残りから") from None
                raise
            # 待ちは 1 つの式: 倍の待ち（下限 0.5 秒・枠の残りを越えれば残り＋ゆらぎ）と Google の言う秒の大きい方。
            # 言われた秒が 0・小さい秒でも倍の待ちより短くならない＝待ちの和は必ず枠の戻る秒へ進み、枠の後の 1 回で止まる
            待ち = min(2 ** i, _待つ上限) * (0.5 + 乱())
            if 待ち >= 残り:
                待ち = 残り + 乱()
            待ち = max(待ち, 言われた秒 or 0)
            眠る(待ち)
            待った += 待ち
            i += 1


def _待てと言われた秒(e) -> float | None:
    """赤の Retry-After（秒の数）を読む。無い・秒の数でない（日付の形・負）なら None＝倍の待ちを使う。
    googleapiclient の赤の resp は見出しを小文字の名で持つ dict（大文字の名も見る）。"""
    resp = getattr(e, "resp", None)
    取る = getattr(resp, "get", None)
    if not callable(取る):
        return None
    v = 取る("retry-after")
    if v is None:
        v = 取る("Retry-After")
    try:
        秒 = float(str(v).strip())
    except (TypeError, ValueError):
        return None
    return 秒 if 秒 >= 0 and 秒 == 秒 and 秒 != float("inf") else None


def _空のセル() -> dict:
    return {"種": "", "値": "", "形": None}


def _セルの型(v: dict) -> dict:
    """Sheets の CellData → {"種","値","形"}（整数の数は int・形は numberFormat そのまま）。"""
    u = v.get("userEnteredValue") or {}
    形 = (v.get("userEnteredFormat") or {}).get("numberFormat") or None
    if "formulaValue" in u:
        return {"種": "式", "値": u["formulaValue"], "形": 形}
    if "numberValue" in u:
        n = u["numberValue"]
        return {"種": "数", "値": int(n) if isinstance(n, float) and n.is_integer() else n, "形": 形}
    if "boolValue" in u:
        return {"種": "真偽", "値": bool(u["boolValue"]), "形": 形}
    if "stringValue" in u:
        return {"種": "字", "値": u["stringValue"], "形": 形}
    if "errorValue" in u:
        return {"種": "誤り", "値": (u["errorValue"] or {}).get("type", ""), "形": 形}
    return {"種": "", "値": "", "形": 形}


_種の頼み = {"式": "formulaValue", "数": "numberValue", "真偽": "boolValue", "字": "stringValue"}


def _セルの頼み(c: dict) -> dict:
    """{"種","値","形"} → updateCells の CellData（空は値を持たない＝消す・形が無ければ表示の形も外す）。"""
    種 = c.get("種", "")
    if 種 == "誤り":
        raise ValueError("誤りのセルは書けない（元の式から直す）")
    if 種 not in ("", *_種の頼み):
        raise ValueError("知らない種のセル")
    out: dict = {}
    if 種:
        out["userEnteredValue"] = {_種の頼み[種]: c["値"]}
    if c.get("形"):
        out["userEnteredFormat"] = {"numberFormat": c["形"]}
    return out


def セルの字(v) -> str:
    """表の値 → 字（12.0→"12"・真偽→TRUE/FALSE・空→""）。"""
    if v is None:
        return ""
    if isinstance(v, bool):
        return "TRUE" if v else "FALSE"
    if isinstance(v, float) and v.is_integer():
        return str(int(v))
    return str(v)


def _引用(x: str) -> str:
    return x.replace("\\", "\\\\").replace("'", "\\'")


def 鍵を読む(*, 鍵の変数名: str, 鍵のファイル: str | None) -> dict:
    """鍵の JSON を file か環境の変数から読む。中身はサービスアカウントの JSON そのままか、その base64（どちらの形も読む）。
    環境の変数 鍵の変数名 が空か無ければ、鍵の変数名 + "_B64" も見る（環境によって名と形が違う＝台帳 K30）。
    それも空なら、分けて置いた鍵 鍵の変数名 + "_1"・"_2"・… を空でない間だけ順につないで読む（1 つの変数の長さに
    限りがある環境は鍵を分けて置く）。無い・読めない時は 開けない（訳に値を入れない・見た変数の名だけを言う）。"""
    if 鍵のファイル:
        try:
            with open(鍵のファイル, encoding="utf-8") as f:
                字 = f.read()
        except OSError as e:
            raise 開けない(f"鍵の file が読めない（{type(e).__name__}）") from None
        出所 = "鍵の file"
    else:
        名たち = [鍵の変数名] + ([] if 鍵の変数名.endswith(鍵のbase64の尾) else [鍵の変数名 + 鍵のbase64の尾])
        名 = next((n for n in 名たち if os.environ.get(n, "").strip()), None)
        if 名 is not None:
            字 = os.environ[名]
            出所 = f"環境の変数 {名}"
        else:
            分けた名たち = 分けた鍵の変数名たち(鍵の変数名)
            if not 分けた名たち:
                raise 開けない(f"鍵が無い（環境の変数 {'・'.join(名たち)}・{鍵の変数名}{鍵の分けた尾}1… が空か無い。"
                              "--鍵のファイル か変数で渡す）")
            字 = "".join(os.environ[n].strip() for n in 分けた名たち)
            出所 = f"環境の変数 {分けた名たち[0]}〜{分けた名たち[-1]} をつないだ物"
    鍵 = 鍵の字を読む(字)
    if 鍵 is None:
        raise 開けない(f"{出所} の中身が JSON でも JSON の base64 でもない（値は出さない）")
    if not isinstance(鍵, dict) or 鍵.get("type") != "service_account":
        raise 開けない(f"{出所} の中身がサービスアカウントの鍵の形でない（値は出さない）")
    return 鍵


鍵のbase64の尾 = "_B64"
鍵の分けた尾 = "_"


def 分けた鍵の変数名たち(鍵の変数名: str) -> list[str]:
    """分けて置いた鍵の変数の名（鍵の変数名_1・_2・…）を、_1 から空でない間だけ順に並べる（空か無い番で終わる）。"""
    名たち = []
    while os.environ.get(n := f"{鍵の変数名}{鍵の分けた尾}{len(名たち) + 1}", "").strip():
        名たち.append(n)
    return 名たち


def 鍵の字を読む(字: str):
    """鍵の字 → JSON の値。そのままの JSON か、その base64（改行・空白を挟んでもよい・url の字の base64 も）。どちらでもなければ None。"""
    字 = (字 or "").strip()
    try:
        return json.loads(字)
    except ValueError:
        pass
    import base64
    import binascii
    詰めた = "".join(字.split())
    for 解く in (base64.b64decode, base64.urlsafe_b64decode):
        try:
            return json.loads(解く(詰めた + "=" * (-len(詰めた) % 4)).decode("utf-8-sig"))
        except (ValueError, binascii.Error, UnicodeDecodeError):
            continue
    return None


def 開く(*, 鍵の変数名: str, 鍵のファイル: str | None, 代理の人の変数名: str | None):
    鍵 = 鍵を読む(鍵の変数名=鍵の変数名, 鍵のファイル=鍵のファイル)
    代理 = ""
    if 代理の人の変数名:
        代理 = os.environ.get(代理の人の変数名, "").strip()
        if not 代理:
            raise 開けない(f"代理の人が無い（環境の変数 {代理の人の変数名} が空か無い）")
    try:
        import google_auth_httplib2
        import httplib2
        from google.oauth2 import service_account
        from googleapiclient.discovery import build
    except ImportError:
        raise 開けない("google の module が無い（google-api-python-client と google-auth を入れる）") from None
    try:
        資格 = service_account.Credentials.from_service_account_info(鍵, scopes=範囲の許し)
    except Exception as e:  # noqa: BLE001 — 鍵の形の誤りの訳に値が混じらないよう型の名だけ出す
        raise 開けない(f"鍵からの資格が作れない（{type(e).__name__}）") from None
    if 代理:
        資格 = 資格.with_subject(代理)
    from drive口.書く窓の札 import 札を持つ口   # 鍵 1 つに書く窓は 1 つ: 最初の書く呼びで PAYROLL_WRITE_LOCK_ROOT_ID の根に札を取る（読むだけの回しは取らない）

    def 時間を切る口():   # 既定の口は時間切れが無い＝答えない Google を何時間も待つ（2026-12-07）
        return google_auth_httplib2.AuthorizedHttp(資格, http=httplib2.Http(timeout=_呼びの秒))
    return 札を持つ口(Googleの口(build("drive", "v3", http=時間を切る口(), cache_discovery=False),
                           build("sheets", "v4", http=時間を切る口(), cache_discovery=False),
                           枠=_読み書きの枠(共有の記録=共有の記録の道(鍵)),
                           Driveの枠=_読み書きの枠(共有の記録=共有の記録の道(鍵) + ".drive")))


class Googleの口:
    def __init__(self, drive, sheets, *, 枠=None, Driveの枠=None) -> None:
        self._d = drive
        self._s = sheets
        self._枠 = 枠 or _読み書きの枠()   # Sheets の枠（読み・書きで別に 50）
        self._Driveの枠 = Driveの枠 or _読み書きの枠()   # Drive v3 の枠（Sheets と別に数える・読み・書きで別に 50）
        self.打った数 = 0   # Google へ打った頼みの実の数（打ち直し・続きの頁も数える＝_実行 が打つたびに足す）

    def _数える(self) -> None:
        self.打った数 += 1

    def _打つ(self, req, **kw):
        """Drive の頼み（Sheets と別の枠で数えて打つ）。打った数は数える。"""
        return _実行(req, 枠=self._Driveの枠, 数える=self._数える, **kw)

    def _表(self, req, **kw):
        """Sheets の頼みは 1 分の枠を数えて打つ（読みの控えは持たない＝読むたびに今の値を打つ。同じ物を 2 度読まないのは呼ぶ側の _一度だけ読む口）。"""
        return _実行(req, 枠=self._枠, 数える=self._数える, **kw)

    def 子を並べる(self, フォルダid: str) -> list[dict]:
        out, token = [], None
        while True:
            r = self._打つ(self._d.files().list(
                q=f"'{_引用(フォルダid)}' in parents and trashed = false",
                fields="nextPageToken, files(id, name, mimeType, createdTime)", pageSize=1000, pageToken=token,
                includeItemsFromAllDrives=True, **_全部のドライブ))
            out += [{"id": f["id"], "name": f["name"], "mimeType": f["mimeType"], "createdTime": f.get("createdTime", "")}
                    for f in r.get("files", [])]
            token = r.get("nextPageToken")
            if not token:
                return out

    def 名で引く(self, 親id: str, 名: str) -> dict | None:
        r = self._打つ(self._d.files().list(
            q=f"name = '{_引用(名)}' and '{_引用(親id)}' in parents and trashed = false",
            fields="files(id, name, mimeType)", pageSize=10,
            includeItemsFromAllDrives=True, **_全部のドライブ))
        fs = r.get("files", [])
        if len(fs) > 1:
            raise LookupError(f"同じ親の下に同じ名の物が {len(fs)} つ在る（どれかを選ばずに止める・訳に名は出さない＝名が組・会社を持つ）")
        return {"id": fs[0]["id"], "name": fs[0]["name"], "mimeType": fs[0]["mimeType"]} if fs else None

    def 表を読む(self, シートid: str, 範囲: str, *, 式で: bool = False, _書く: bool = False) -> list[list[str]]:
        """毎回今の値を読む。_書く=True は書く前の照らし・読み直し（書く枠で数える）。"""
        形 = {**読む形, "valueRenderOption": "FORMULA"} if 式で else 読む形
        r = self._表(self._s.spreadsheets().values().get(spreadsheetId=シートid, range=範囲, **形), 書く=_書く)
        return 見出しの幅に揃える([[セルの字(v) for v in row] for row in r.get("values", [])])

    def 表へ書く(self, シートid: str, 範囲: str, 値: list[list], *, 読んだ版: str | None = None) -> None:
        self._版を照らす(シートid, 読んだ版)
        self._表(self._s.spreadsheets().values().update(
            spreadsheetId=シートid, range=範囲, valueInputOption="RAW", body={"values": 値}), 書く=True)

    def 表へ足す(self, シートid: str, 範囲: str, 値: list[list]) -> None:
        self._表(self._s.spreadsheets().values().append(
            spreadsheetId=シートid, range=範囲, valueInputOption="RAW", insertDataOption="INSERT_ROWS",
            body={"values": 値}), 二つできる=True, 書く=True)

    def _まとめて打って読む(self, シートid: str, 範囲たち: list[str], *, 書く: bool = False) -> list[list[list[str]]]:
        r = self._表(self._s.spreadsheets().values().batchGet(spreadsheetId=シートid, ranges=list(範囲たち), **読む形), 書く=書く)
        vs = r.get("valueRanges", [])
        if len(vs) != len(範囲たち):
            raise RuntimeError(f"まとめて読んだ範囲の数が違う（頼んだ {len(範囲たち)}・返った {len(vs)}）")
        return [見出しの幅に揃える([[セルの字(v) for v in row] for row in x.get("values", [])]) for x in vs]

    def 表をまとめて読む(self, シートid: str, 範囲たち: list[str]) -> list[list[list[str]]]:
        """同じシートの範囲たちを 1 回の頼み（values.batchGet）で読む＝範囲の数だけ 1 分の枠を使わない。並びは範囲たちのまま。毎回今の値を読む。"""
        if not 範囲たち:
            return []
        return self._まとめて打って読む(シートid, list(範囲たち))

    def 表へまとめて書く(self, シートid: str, 書く: list[tuple[str, list[list]]], *,
                   前の値: list[list[list]] | None = None) -> None:
        """範囲と値の対たちを values.batchUpdate（RAW）で書く。頭のセルだけの範囲は値の終わりまで広げる（drive口.終わりまで＝照らしと読み直しが書いた所を全部読む）。塊（drive口.塊に割る＝1 つの頼みの 2MB の内）ごとに:
        前の値があれば batchGet 1 回で今の値と照らし、違えば 版が違う で書かない → batchUpdate 1 回 → batchGet 1 回で読み直し、
        書いた値と違えば 読み直しが違う で止める。2 つ目からの塊で止まれば 途中まで書いた（済んだ塊の数を持つ）で止める。"""
        from drive口 import 塊に割る, 書いた所が同じか, 途中まで書いた, 読み直しが違う, 終わりまで
        書く = [(終わりまで(r, v), v) for r, v in 書く]
        if 前の値 is not None and len(前の値) != len(書く):
            raise ValueError(f"前の値の数が書く数と違う（書く {len(書く)}・前の値 {len(前の値)}）")
        if not 書く:
            return
        塊たち = 塊に割る(書く)
        for k, (始め, 終わり) in enumerate(塊たち):
            塊 = 書く[始め:終わり]
            try:
                範囲たち = [r for r, _ in 塊]
                if 前の値 is not None:
                    今 = self._まとめて打って読む(シートid, 範囲たち, 書く=True)
                    for (r, _), 前, 今の値 in zip(塊, 前の値[始め:終わり], 今):
                        if not 同じ中身(今の値, 前):
                            raise 版が違う("読んだ後に書かれた範囲が在る＝この塊を書かない。読み直して組み直す（訳に名・値を入れない）")
                self._表(self._s.spreadsheets().values().batchUpdate(spreadsheetId=シートid, body={
                    "valueInputOption": "RAW", "data": [{"range": r, "values": v} for r, v in 塊]}), 書く=True)
                読み直し = self._まとめて打って読む(シートid, 範囲たち, 書く=True)
                for (r, v), 今の値 in zip(塊, 読み直し):
                    if not 書いた所が同じか(今の値, v):
                        raise 読み直しが違う("書いた後に読み直した値が書いた値と違う（訳に名・値を入れない）")
            except Exception as e:
                if k == 0:
                    raise
                raise 途中まで書いた(k, len(塊たち), 始め) from e

    def タブを並べる(self, シートid: str) -> list[str]:
        r = self._表(self._s.spreadsheets().get(spreadsheetId=シートid, fields="sheets.properties.title"))
        return [s["properties"]["title"] for s in r.get("sheets", [])]

    def ファイルを読む(self, file_id: str) -> bytes:
        m = self._打つ(self._d.files().get(fileId=file_id, fields="mimeType", **_全部のドライブ))["mimeType"]
        if m == シートのmime:
            raise シートは読めない()
        if m.startswith(_Googleの物の頭):
            raise Googleの物は読めない(m)
        return self._打つ(self._d.files().get_media(fileId=file_id, **_全部のドライブ))

    def ファイルを複製する(self, file_id: str, 親id: str, 名: str) -> str:
        """files.copy＝Drive の中で丸ごと写す（シートは全部のタブ・書式ごと。中身を手元へ持たない）。
        新しい file を作る頼み＝二つできる（届いたか分からない打ち直しをしない）。"""
        f = self._打つ(self._d.files().copy(fileId=file_id, body={"name": 名, "parents": [親id]},
                                 fields="id", **_全部のドライブ), 二つできる=True, 書く=True)
        return f["id"]

    def ファイルを置く(self, 親id: str, 名: str, 中身: bytes, mime: str) -> str:
        from googleapiclient.http import MediaInMemoryUpload
        f = self._打つ(self._d.files().create(body={"name": 名, "parents": [親id]},
                                   media_body=MediaInMemoryUpload(中身, mimetype=mime, resumable=False),
                                   fields="id", **_全部のドライブ), 二つできる=True, 書く=True)
        return f["id"]

    def ファイルを書き換える(self, file_id: str, 中身: bytes, *, 読んだ版: str | None = None) -> None:
        """在る file の中身だけを置き換える（files.update に media だけ＝body を渡さず名・親を変えない・新しい file を作らない）。
        mime は今の file の物のまま。Google の物は中身を持たないので拒む（ValueError）。
        同じ中身を 2 回届けても 1 つ＝二つできる頼みでない（429・5xx を打ち直してよい）。
        読んだ版 を渡すと、今の版が違えば（読んだ後にほかが書いた）版が違う で書かずに止める。"""
        self._版を照らす(file_id, 読んだ版)
        m = self._打つ(self._d.files().get(fileId=file_id, fields="mimeType", **_全部のドライブ), 書く=True)["mimeType"]
        if m.startswith(_Googleの物の頭):
            raise ValueError(f"中身を書き換えられない種類の file（{m}）")
        from googleapiclient.http import MediaInMemoryUpload
        self._打つ(self._d.files().update(fileId=file_id,
                                    media_body=MediaInMemoryUpload(bytes(中身), mimetype=m, resumable=False),
                                    fields="id", **_全部のドライブ), 書く=True)

    def _作る(self, 親id: str, 名: str, mime: str) -> str:
        return self._打つ(self._d.files().create(body={"name": 名, "parents": [親id], "mimeType": mime},
                                      fields="id", **_全部のドライブ), 二つできる=True, 書く=True)["id"]

    def シートを作る(self, 親id: str, 名: str, タブたち: list[str] | None = None) -> str:
        """シートを作り、タブたちを渡せばその名のタブを並びどおりに持たせる（file を作る打ちとタブの打ちは別＝間で落ちれば
        初めの 1 枚のシートが残る。続きは 作ったシートにタブを持たせる を同じ並びで打ち直す）。"""
        i = self._作る(親id, 名, シートのmime)
        if タブたち:
            self.作ったシートにタブを持たせる(i, list(タブたち))
        return i

    def 作ったシートにタブを持たせる(self, シートid: str, タブたち: list[str]) -> None:
        """作ったばかりのシートにだけ打つ（人の作ったシートへ打たない＝在る 1 枚のタブを改名する）。足りないタブを足し（何度打っても
        同じ・消さない）、在るタブがどれも並びに無い 1 枚だけ（作った時の初めの 1 枚）なら、それを最初の名へ改名する。"""
        r = self._表(self._s.spreadsheets().get(spreadsheetId=シートid, fields="sheets.properties(sheetId,title)"), 書く=True)
        在る = [(x["properties"]["sheetId"], x["properties"]["title"]) for x in r.get("sheets", [])]
        名たち = [t for _, t in 在る]
        足りない = [t for t in タブたち if t not in 名たち]
        if not 足りない:
            return
        頼み = []
        if len(在る) == 1 and not any(t in 名たち for t in タブたち):
            頼み.append({"updateSheetProperties": {"properties": {"sheetId": 在る[0][0], "title": 足りない[0]}, "fields": "title"}})
            足りない = 足りない[1:]
        頼み += [{"addSheet": {"properties": {"title": t}}} for t in 足りない]
        self._表(self._s.spreadsheets().batchUpdate(spreadsheetId=シートid, body={"requests": 頼み}), 書く=True)

    def タブを足す(self, シートid: str, タブたち: list[str]) -> None:
        """在るシートへ足りないタブだけを後ろへ足す（addSheet・改名しない・在るタブは触らない・何度打っても同じ）。"""
        r = self._表(self._s.spreadsheets().get(spreadsheetId=シートid, fields="sheets.properties.title"), 書く=True)
        在る = {x["properties"]["title"] for x in r.get("sheets", [])}
        足りない = [t for t in dict.fromkeys(タブたち) if t not in 在る]
        if not 足りない:
            return
        self._表(self._s.spreadsheets().batchUpdate(spreadsheetId=シートid, body={"requests": [
            {"addSheet": {"properties": {"title": t}}} for t in 足りない]}), 書く=True)

    def _タブのid(self, シートid: str) -> list[tuple[int, str]]:
        r = self._表(self._s.spreadsheets().get(spreadsheetId=シートid, fields="sheets.properties(sheetId,title)"), 書く=True)
        return [(x["properties"]["sheetId"], x["properties"]["title"]) for x in r.get("sheets", [])]

    def タブの名を変える(self, シートid: str, 名の対: list[tuple[str, str]]) -> None:
        """[(前の名, 新しい名)] を 1 回の batchUpdate（updateSheetProperties の title）で（全部当たるか何も当たらない）。
        前の名が無ければ 見つからない、新しい名が既に在る（前の名どうしの入れ替えを除く）なら ValueError で何も変えない。"""
        対 = [(str(a), str(b)) for a, b in 名の対 if a != b]
        if not 対:
            return
        在る = self._タブのid(シートid)
        ids = {t: i for i, t in 在る}
        前たち = {a for a, _ in 対}
        if any(a not in ids for a, _ in 対):
            raise 見つからない("変える前の名のタブが無い（訳に名を入れない）")
        if any(b in ids and b not in 前たち for _, b in 対) or len({b for _, b in 対}) != len(対):
            raise ValueError("新しい名のタブが既に在る・同じ新しい名が 2 つ＝変えない")
        self._表(self._s.spreadsheets().batchUpdate(spreadsheetId=シートid, body={"requests": [
            {"updateSheetProperties": {"properties": {"sheetId": ids[a], "title": b}, "fields": "title"}} for a, b in 対]}),
            書く=True)

    def タブの並びを変える(self, シートid: str, 並び: list[str]) -> None:
        """並びのタブを頭から並びどおりに置く（updateSheetProperties の index・中身は触らない・既にその並びなら打たない）。"""
        在る = self._タブのid(シートid)
        ids = {t: i for i, t in 在る}
        並び = list(dict.fromkeys(並び))
        if any(t not in ids for t in 並び):
            raise 見つからない("並べるタブが無い（訳に名を入れない）")
        if [t for _, t in 在る][:len(並び)] == 並び:
            return
        self._表(self._s.spreadsheets().batchUpdate(spreadsheetId=シートid, body={"requests": [
            {"updateSheetProperties": {"properties": {"sheetId": ids[t], "index": k}, "fields": "index"}}
            for k, t in enumerate(並び)]}), 書く=True)

    def タブを写す(self, シートid: str, 元のタブ: str, 新しい名: str) -> None:
        """同じシートの中でタブを丸ごと写す（duplicateSheet・値・式・形ごと・元のすぐ後ろ・元は変えない）。
        元が無ければ 見つからない、新しい名が既に在れば ValueError で何も打たない。"""
        在る = self._タブのid(シートid)
        位置 = [k for k, (_, t) in enumerate(在る) if t == 元のタブ]
        if len(位置) != 1:
            raise 見つからない("写す元のタブが無い（訳に名を入れない）")
        if any(t == 新しい名 for _, t in 在る):
            raise ValueError("新しい名のタブが既に在る＝写さない")
        self._表(self._s.spreadsheets().batchUpdate(spreadsheetId=シートid, body={"requests": [{"duplicateSheet": {
            "sourceSheetId": 在る[位置[0]][0], "insertSheetIndex": 位置[0] + 1, "newSheetName": 新しい名}}]}), 書く=True)

    def タブを消す(self, シートid: str, タブ: str, 読んだ中身: list[list]) -> None:
        """既定の口は消さない（消せない で止まる）。消すのは drive口.消しを開く で名指しの命令が開けた口だけ。"""
        消さない("タブを消す")

    def _タブを消す(self, シートid: str, タブ: str, 読んだ中身: list[list]) -> None:
        """タブを丸ごと消す（deleteSheet）。消す前に今の中身を読み、読んだ中身（控えに置いた物）と違えば 版が違う で消さない。"""
        今 = self.表を読む(シートid, 範囲(タブ), _書く=True)
        if not 同じ中身(今, 読んだ中身):
            raise 版が違う("タブの中身が読んだ時と違う＝消さない。読み直して控えを取り直す")
        ids = [i for i, t in self._タブのid(シートid) if t == タブ]
        if len(ids) != 1:
            raise 見つからない("タブが無い（訳に名を入れない）")
        self._表(self._s.spreadsheets().batchUpdate(spreadsheetId=シートid, body={"requests": [
            {"deleteSheet": {"sheetId": ids[0]}}]}), 書く=True)

    def 式を書く(self, シートid: str, タブ: str, 式: str, *, 読んだ版: str | None = None) -> None:
        """式だけのタブを空けて A1 に式を 1 つだけ置く（1 回の batchUpdate＝タブ全部の値と式を消す updateCells と
        A1 へ式を置く updateCells。途中の姿を残さない）。A1 の外に値や旧い式が残ると ARRAYFORMULA が広がれず #REF! になる＝
        A1 だけ書く道は持たない。式は型.json の「式」の字だけを渡す（人や表から読んだ字を通さない）。同じ式を 2 度置いても同じ。"""
        if not isinstance(式, str) or not 式.startswith("="):
            raise ValueError("式は = で始まる字")
        self._版を照らす(シートid, 読んだ版)
        r = self._表(self._s.spreadsheets().get(spreadsheetId=シートid, fields="sheets.properties(sheetId,title)"), 書く=True)
        ss = [x for x in r.get("sheets", []) if x["properties"]["title"] == タブ]
        if len(ss) != 1:
            raise 見つからない("タブが無い（訳に名を入れない）")
        sid = ss[0]["properties"]["sheetId"]
        self._表(self._s.spreadsheets().batchUpdate(spreadsheetId=シートid, body={"requests": [
            {"updateCells": {"range": {"sheetId": sid}, "fields": "userEnteredValue"}},
            {"updateCells": {"start": {"sheetId": sid, "rowIndex": 0, "columnIndex": 0},
                             "rows": [{"values": [{"userEnteredValue": {"formulaValue": 式}}]}],
                             "fields": "userEnteredValue"}}]}), 書く=True)

    def セルを読む(self, シートid: str, タブ: str) -> list[list[dict]]:
        """タブの全部のセルを、人が入れた値（userEnteredValue）の型と表示の形（numberFormat）つきで読む（字にしない）。
        ARRAYFORMULA が広げたセルは人が入れた値を持たない＝空で返る（式の頭の 1 つだけが式）。"""
        r = self._表(self._s.spreadsheets().get(
            spreadsheetId=シートid, ranges=[範囲(タブ)], includeGridData=True,
            fields="sheets(data(startRow,startColumn,rowData(values(userEnteredValue,userEnteredFormat(numberFormat)))))"))
        ss = r.get("sheets", [])
        if len(ss) != 1:
            raise 見つからない("タブが無い（訳に名を入れない）")
        out: list[list[dict]] = []
        for d in ss[0].get("data", []):
            r0, c0 = d.get("startRow", 0), d.get("startColumn", 0)
            for i, row in enumerate(d.get("rowData", [])):
                while len(out) <= r0 + i:
                    out.append([])
                行 = out[r0 + i]
                for j, v in enumerate(row.get("values", [])):
                    while len(行) <= c0 + j:
                        行.append(_空のセル())
                    行[c0 + j] = _セルの型(v)
        return out

    def セルを書く(self, シートid: str, タブ: str, 行: int, 列: int, 値: list[list[dict]], *,
                 読んだ版: str | None = None) -> None:
        """セルを読む の形のセルを (行, 列)（0 起点）から 1 回の updateCells で書く（値の型と表示の形をそのまま・空は値も形も外す）。"""
        if 行 < 0 or 列 < 0:
            raise ValueError("行と列は 0 起点の正の数")
        rows = [{"values": [_セルの頼み(c) for c in r]} for r in 値]
        self._版を照らす(シートid, 読んだ版)
        r = self._表(self._s.spreadsheets().get(spreadsheetId=シートid, fields="sheets.properties(sheetId,title)"), 書く=True)
        ss = [x for x in r.get("sheets", []) if x["properties"]["title"] == タブ]
        if len(ss) != 1:
            raise 見つからない("タブが無い（訳に名を入れない）")
        sid = ss[0]["properties"]["sheetId"]
        self._表(self._s.spreadsheets().batchUpdate(spreadsheetId=シートid, body={"requests": [
            {"updateCells": {"start": {"sheetId": sid, "rowIndex": 行, "columnIndex": 列}, "rows": rows,
                             "fields": "userEnteredValue,userEnteredFormat.numberFormat"}}]}), 書く=True)

    def タブを守る(self, シートid: str, タブ: str, 説明: str) -> None:
        """タブ全体を守る（addProtectedRange・書くと警告が出る形＝warningOnly）。既に守りが在れば足さない（何度打っても同じ）。"""
        r = self._表(self._s.spreadsheets().get(
            spreadsheetId=シートid, fields="sheets(properties(sheetId,title),protectedRanges(range))"), 書く=True)
        ss = [x for x in r.get("sheets", []) if x["properties"]["title"] == タブ]
        if len(ss) != 1:
            raise 見つからない("タブが無い（訳に名を入れない）")
        if ss[0].get("protectedRanges"):
            return
        self._表(self._s.spreadsheets().batchUpdate(spreadsheetId=シートid, body={"requests": [{"addProtectedRange": {
            "protectedRange": {"range": {"sheetId": ss[0]["properties"]["sheetId"]}, "description": 説明, "warningOnly": True}}}]}),
            書く=True)

    def 名を変える(self, file_id: str, 新しい名: str) -> None:
        """file の名だけを変える（中身・親はそのまま・共有ドライブ込み）。"""
        self._打つ(self._d.files().update(fileId=file_id, body={"name": 新しい名}, fields="id, name", **_全部のドライブ), 書く=True)

    def 移す(self, file_id: str, 新しい親id: str) -> None:
        """file を別のフォルダへ移す（今の親を全部外して新しい親だけにする・共有ドライブ込み）。"""
        親 = self._打つ(self._d.files().get(fileId=file_id, fields="parents", **_全部のドライブ), 書く=True).get("parents", [])
        self._打つ(self._d.files().update(fileId=file_id, addParents=新しい親id, removeParents=",".join(親),
                               fields="id, parents", **_全部のドライブ), 書く=True)

    def 印を書く(self, file_id: str, 鍵: str, 値: str) -> None:
        """file に見えない印を 1 つ書く（appProperties＝この口の app だけが読む。中身・名・親はそのまま・同じ鍵は上書き）。"""
        self._打つ(self._d.files().update(fileId=file_id, body={"appProperties": {鍵: 値}}, fields="id",
                               **_全部のドライブ), 書く=True)

    def 印を読む(self, file_id: str) -> dict[str, str]:
        """file の印たち（appProperties・無ければ {}）。"""
        return dict(self._打つ(self._d.files().get(fileId=file_id, fields="appProperties", **_全部のドライブ))
                    .get("appProperties") or {})

    def リンク(self, file_id: str) -> str:
        """file を開く URL（表へは id でなくこの URL を書く）。"""
        return self._打つ(self._d.files().get(fileId=file_id, fields="webViewLink", **_全部のドライブ))["webViewLink"]

    def フォルダを作る(self, 親id: str, 名: str) -> str:
        return self._作る(親id, 名, フォルダのmime)

    def 親を読む(self, file_id: str) -> dict:
        """file の親と共有ドライブ（Drive v3 の parents・driveId）→ {"親": id か None, "ドライブ": id か None}。
        共有ドライブの頭は parents を持たず driveId が自分＝親 None。マイドライブの物は driveId を持たない＝ドライブ None。"""
        f = self._打つ(self._d.files().get(fileId=file_id, fields="parents, driveId", **_全部のドライブ))
        親たち = f.get("parents") or []
        return {"親": 親たち[0] if 親たち else None, "ドライブ": f.get("driveId") or None}

    def 版の履歴を読む(self, file_id: str) -> list[dict]:
        """file の版の履歴（Drive の revisions・古い順）→ [{"いつ": RFC3339, "誰": 書いた人の宛名か名}]。シートは Google が
        近い書き込みを 1 つの版にまとめる（1 つの版に書いた記録が何行も当たる）。書いた記録の点検が突き合わせる。"""
        out, token = [], None
        while True:
            r = self._打つ(self._d.revisions().list(
                fileId=file_id, pageSize=1000, pageToken=token,
                fields="nextPageToken, revisions(modifiedTime, lastModifyingUser(displayName, emailAddress))"))
            for v in r.get("revisions", []):
                人 = v.get("lastModifyingUser") or {}
                out.append({"いつ": v.get("modifiedTime", ""), "誰": 人.get("emailAddress") or 人.get("displayName") or ""})
            token = r.get("nextPageToken")
            if not token:
                return out

    def 版を読む(self, file_id: str, *, _書く: bool = False) -> str:
        """今の版（Drive の version＝中身・表が変わるたびに増える）。書く前に照らすために読んで持つ。"""
        return str(self._打つ(self._d.files().get(fileId=file_id, fields="version", **_全部のドライブ), 書く=_書く)["version"])

    def _版を照らす(self, file_id: str, 読んだ版: str | None) -> None:
        if 読んだ版 is None:
            return
        今 = self.版を読む(file_id, _書く=True)   # 書く途中の読み＝尽きたら 上限で書けない（書く側の知らせを残す）
        if 今 != str(読んだ版):
            raise 版が違う(f"読んだ後に書かれている（読んだ版 {読んだ版}・今の版 {今}）＝上書きしない。読み直して組み直す")

    def 字を読む(self, file_id: str) -> str:
        return 字にする(self.ファイルを読む(file_id))

    def 行を消す(self, シートid: str, タブ: str, 行番号: int, 読んだ行: list) -> None:
        """既定の口は消さない（消せない で止まる）。消すのは drive口.消しを開く で名指しの命令が開けた口だけ。"""
        消さない("行を消す")

    def _行を消す(self, シートid: str, タブ: str, 行番号: int, 読んだ行: list) -> None:
        """タブの 行番号（1 起点）の行を消す。消す前に今の行を読み、読んだ行と違えば（ほかが書いた・行がずれた）
        版が違う で消さない。2 回届けば 2 行消える＝二つできる頼み（5xx は打ち直さない）。"""
        if not isinstance(行番号, int) or isinstance(行番号, bool) or 行番号 < 1:
            raise ValueError(f"行番号は 1 起点の数（{行番号!r}）")
        今 = self.表を読む(シートid, 範囲(タブ, f"{行番号}:{行番号}"), _書く=True)
        if not 同じ行(今[0] if 今 else [], 読んだ行):
            raise 版が違う(f"タブの {行番号} 行目が読んだ時と違う＝消さない。読み直して組み直す")
        r = self._表(self._s.spreadsheets().get(spreadsheetId=シートid, fields="sheets.properties(sheetId,title)"), 書く=True)
        ids = [s["properties"]["sheetId"] for s in r.get("sheets", []) if s["properties"]["title"] == タブ]
        if len(ids) != 1:
            raise 見つからない("タブが無い（訳に名を入れない）")
        self._表(self._s.spreadsheets().batchUpdate(spreadsheetId=シートid, body={"requests": [{"deleteDimension": {
            "range": {"sheetId": ids[0], "dimension": "ROWS", "startIndex": 行番号 - 1, "endIndex": 行番号}}}]}),
            二つできる=True, 書く=True)

    def 列を消す(self, シートid: str, タブ: str, 列番号: int, 読んだ列: list) -> None:
        """既定の口は消さない（消せない で止まる）。消すのは drive口.消しを開く で「列を消す」が開けた口だけ。"""
        消さない("列を消す")

    def _列を消す(self, シートid: str, タブ: str, 列番号: int, 読んだ列: list) -> None:
        """タブの 列番号（1 起点）の列を消す（deleteDimension COLUMNS・右の列は 1 つ左へ詰まる）。消す前に今の列を読み、
        読んだ列（見出しから下へ）と違えば 版が違う で消さない。2 回届けば 2 列消える＝二つできる頼み（5xx は打ち直さない）。"""
        from drive口 import 列の値
        if not isinstance(列番号, int) or isinstance(列番号, bool) or 列番号 < 1:
            raise ValueError(f"列番号は 1 起点の数（{列番号!r}）")
        字 = 列の字(列番号)
        今 = self.表を読む(シートid, 範囲(タブ, f"{字}:{字}"), _書く=True)
        if 列の値(今, 0) != 列の値([[c] for c in 読んだ列], 0):
            raise 版が違う(f"タブの {列番号} 列目が読んだ時と違う＝消さない。読み直して組み直す")
        ids = [i for i, t in self._タブのid(シートid) if t == タブ]
        if len(ids) != 1:
            raise 見つからない("タブが無い（訳に名を入れない）")
        self._表(self._s.spreadsheets().batchUpdate(spreadsheetId=シートid, body={"requests": [{"deleteDimension": {
            "range": {"sheetId": ids[0], "dimension": "COLUMNS", "startIndex": 列番号 - 1, "endIndex": 列番号}}}]}),
            二つできる=True, 書く=True)

    def 行をまとめて消す(self, シートid: str, タブ: str, 行たち: list[tuple[int, list]]) -> None:
        """既定の口は消さない（消せない で止まる）。消すのは drive口.消しを開く で「行を消す」が開けた口だけ。"""
        消さない("行を消す")

    def _行をまとめて消す(self, シートid: str, タブ: str, 行たち: list[tuple[int, list]]) -> None:
        """タブの行たち（1 起点の行番号と読んだ行の対）を、batchGet 1 回で今の行と照らし（1 つでも違えば 版が違う で何も消さない）、
        deleteDimension を後ろの行から並べた batchUpdate 1 回で消す（前の行を消して後ろがずれない）。二つできる頼み。"""
        from drive口 import 行たちを照らす
        行たち = 行たちを照らす(行たち)
        if not 行たち:
            return
        今 = self._まとめて打って読む(シートid, [範囲(タブ, f"{n}:{n}") for n, _ in 行たち], 書く=True)
        for (n, 読んだ), g in zip(行たち, 今):
            if not 同じ行(g[0] if g else [], 読んだ):
                raise 版が違う(f"タブの {n} 行目が読んだ時と違う＝どの行も消さない。読み直して組み直す")
        ids = [i for i, t in self._タブのid(シートid) if t == タブ]
        if len(ids) != 1:
            raise 見つからない("タブが無い（訳に名を入れない）")
        self._表(self._s.spreadsheets().batchUpdate(spreadsheetId=シートid, body={"requests": [{"deleteDimension": {
            "range": {"sheetId": ids[0], "dimension": "ROWS", "startIndex": n - 1, "endIndex": n}}}
            for n, _ in sorted(行たち, key=lambda x: -x[0])]}), 二つできる=True, 書く=True)

    def 格子を読む(self, シートid: str) -> dict[str, tuple[int, int]]:
        """タブ → (行の数, 列の数)。格子の外のセルへの 表へ書く は Google が 400（exceeds grid limits）で拒む。"""
        r = self._表(self._s.spreadsheets().get(
            spreadsheetId=シートid, fields="sheets.properties(title,gridProperties(rowCount,columnCount))"))
        return {s["properties"]["title"]: (int(s["properties"].get("gridProperties", {}).get("rowCount", 0)),
                                           int(s["properties"].get("gridProperties", {}).get("columnCount", 0)))
                for s in r.get("sheets", [])}

    def 格子を広げる(self, シートid: str, タブ: str, 行の数: int, 列の数: int) -> None:
        """タブの格子を少なくとも 行の数 × 列の数 にする（今より狭めない）。大きさを決めて渡す頼み（足す頼みでない）＝
        2 度届けても同じ大きさ・打ち直してよい。今で足りれば何も書かない。"""
        r = self._表(self._s.spreadsheets().get(
            spreadsheetId=シートid, fields="sheets.properties(sheetId,title,gridProperties(rowCount,columnCount))"), 書く=True)
        ps = [s["properties"] for s in r.get("sheets", []) if s["properties"]["title"] == タブ]
        if len(ps) != 1:
            raise 見つからない("タブが無い（訳に名を入れない）")
        今 = ps[0].get("gridProperties", {})
        行, 列 = max(int(今.get("rowCount", 0)), 行の数), max(int(今.get("columnCount", 0)), 列の数)
        if (行, 列) == (int(今.get("rowCount", 0)), int(今.get("columnCount", 0))):
            return
        self._表(self._s.spreadsheets().batchUpdate(spreadsheetId=シートid, body={"requests": [{"updateSheetProperties": {
            "properties": {"sheetId": ps[0]["sheetId"], "gridProperties": {"rowCount": 行, "columnCount": 列}},
            "fields": "gridProperties.rowCount,gridProperties.columnCount"}}]}), 書く=True)
