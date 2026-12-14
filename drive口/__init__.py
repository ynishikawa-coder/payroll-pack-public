"""Drive口 — パックが自分で Google Drive（Drive v3・Sheets v4）を開いて読み書きする口。

形の約束（窓3 と窓4・2026-11-27）の正本はこの file。名と引数を変える時は使う側（出口/出す.py）と揃える。
- 鍵と置き場の根の id はパックの外から受け取る（鍵は引数の file か環境の変数の名・根は引数か環境の変数の名）。
  鍵の値・実の id はこの repo に置かない。
- google の module はここでは import しない（開く の中でだけ import する）。入っていない環境でも import でき、
  試験は 作り物.作り物のDrive で回る。
"""
from __future__ import annotations

from typing import Protocol, runtime_checkable

鍵の変数名の既定 = "GOOGLE_DRIVE_SA_JSON"
根の変数名の既定 = "PAYROLL_OFFICE_ROOT_ID"
札の根の変数名の既定 = "PAYROLL_WRITE_LOCK_ROOT_ID"   # 書く窓の札を置くフォルダの id（事務所の根と分ける＝写しへ書く回しも本番の根を渡さず札を取る）


@runtime_checkable
class Drive口(Protocol):
    def 子を並べる(self, フォルダid: str) -> list[dict]: ...  # {"id","name","mimeType","createdTime"}（createdTime＝作った時の ISO の字・字の順＝作った順）
    def 名で引く(self, 親id: str, 名: str) -> dict | None: ...  # 子の 1 つ（無ければ None・2 つ以上なら LookupError）
    def 表を読む(self, シートid: str, 範囲: str, *, 式で: bool = False) -> list[list[str]]: ...  # A1 記法。式で=True は計算結果でなくセルの式を読む。返す格子の形は 見出しの幅に揃える（行の末の空の有無で長さを変えない）
    def 表へ書く(self, シートid: str, 範囲: str, 値: list[list], *, 読んだ版: str | None = None) -> None: ...  # 読んだ版＝版を読む の返り（違えば 版が違う で書かずに止める）
    def 表へ足す(self, シートid: str, 範囲: str, 値: list[list]) -> None: ...
    def タブを並べる(self, シートid: str) -> list[str]: ...
    def 表をまとめて読む(self, シートid: str, 範囲たち: list[str]) -> list[list[list[str]]]: ...  # 同じシートの範囲たちを 1 回の頼みで（並びは範囲たちのまま。使う側は まとめて読む を通す）
    def タブを足す(self, シートid: str, タブたち: list[str]) -> None: ...  # 在るシートへ足りないタブだけを後ろへ足す（改名しない・消さない・何度打っても同じ）
    def 名を変える(self, file_id: str, 新しい名: str) -> None: ...  # file の名だけを変える（中身・親はそのまま）
    def ファイルを読む(self, file_id: str) -> bytes: ...  # 中身を持つ file だけ（Google の物は拒む＝書き出しは 1 枚目のタブしか出ない。タブは 表を読む・写しは ファイルを複製する）
    def ファイルを複製する(self, file_id: str, 親id: str, 名: str) -> str: ...  # file を丸ごと写した新しい file id（シートは全部のタブ・中身・mime をそのまま＝元は変えない）
    def ファイルを置く(self, 親id: str, 名: str, 中身: bytes, mime: str) -> str: ...  # 新しい file id
    def ファイルを書き換える(self, file_id: str, 中身: bytes, *, 読んだ版: str | None = None) -> None: ...  # 在る file の中身だけを置き換える（作らない・名と親と mime はそのまま・Google の物は拒む・無ければ 見つからない）
    def シートを作る(self, 親id: str, 名: str, タブたち: list[str] | None = None) -> str: ...  # タブたち＝その名のタブを並びどおりに
    def 作ったシートにタブを持たせる(self, シートid: str, タブたち: list[str]) -> None: ...  # 作ったばかりのシートにだけ打つ: 足りないタブを足し、在るタブがどれも並びに無い 1 枚だけ（作った時の初めの 1 枚）なら最初の名へ改名（何度打っても同じ・消さない）
    def 移す(self, file_id: str, 新しい親id: str) -> None: ...  # 今の親を外して新しい親へ
    def 印を書く(self, file_id: str, 鍵: str, 値: str) -> None: ...  # file に見えない印を 1 つ書く（中身・名・親はそのまま・同じ鍵は上書き・何度打っても同じ。file を移す が移す前に移す元を書く）
    def 印を読む(self, file_id: str) -> dict[str, str]: ...  # file の印たち（無ければ {}）
    def リンク(self, file_id: str) -> str: ...  # 開く URL（表へ書く時は id でなく URL）
    def フォルダを作る(self, 親id: str, 名: str) -> str: ...
    def 版を読む(self, file_id: str) -> str: ...  # 今の版（file かシートが変わるたびに増える・Drive の version）
    def 字を読む(self, file_id: str) -> str: ...  # 中身を字で（BOM を落とし改行を LF にそろえる＝字にする）
    def 行を消す(self, シートid: str, タブ: str, 行番号: int, 読んだ行: list) -> None: ...  # 既定の口（開く・作り物）では 消せない で止まる。消しを開く で開けた口だけが消す（1 起点。今の行が読んだ行と違えば 版が違う で消さない）
    def 表へまとめて書く(self, シートid: str, 書く: list[tuple[str, list[list]]], *, 前の値: list[list[list]] | None = None) -> None: ...  # [(範囲, 値)] を 1 回の頼み（RAW）で書いて読み直す（前の値＝範囲ごとの読んだ値・今と違えば 版が違う で書かない・読み直しが違えば 読み直しが違う・頼みの上限で塊に割り、塊ごとに全部当たるか何も当たらない・途中で止まれば 途中まで書いた）
    def 行をまとめて消す(self, シートid: str, タブ: str, 行たち: list[tuple[int, list]]) -> None: ...  # [(行番号, 読んだ行)] を 1 回の頼みで後ろの行から消す。既定の口では 消せない で止まる（行を消す の開けで開けた口だけが消す・1 行でも読んだ行と違えば 版が違う で何も消さない）
    def 格子を読む(self, シートid: str) -> dict[str, tuple[int, int]]: ...  # タブ → (行の数, 列の数)＝タブの格子（その外のセルへは書けない）
    def 格子を広げる(self, シートid: str, タブ: str, 行の数: int, 列の数: int) -> None: ...  # 格子を少なくともこの大きさへ（狭めない・同じ頼みを 2 度届けても同じ）
    def 式を書く(self, シートid: str, タブ: str, 式: str, *, 読んだ版: str | None = None) -> None: ...  # 式だけのタブを空けて A1 に式を 1 つだけ置く（A1 の外の値・式も消す＝ARRAYFORMULA が広がれる・値を書く道は持たない）
    def セルを読む(self, シートid: str, タブ: str) -> list[list[dict]]: ...  # タブの全部のセルを型と表示の形つきで {"種": 字|数|真偽|式|誤り|"", "値", "形": numberFormat か None}（字にしない＝戻す前の控えを型どおりに写す）
    def セルを書く(self, シートid: str, タブ: str, 行: int, 列: int, 値: list[list[dict]], *, 読んだ版: str | None = None) -> None: ...  # セルを読む の形のセルを (行, 列)（0 起点）から型と表示の形のまま書く（数は数・日付は数と形・空は空けて形も外す。誤りは書けず止める）
    def タブを守る(self, シートid: str, タブ: str, 説明: str) -> None: ...  # タブに守り（人が書けば知らせる）を付ける（在れば何もしない）
    def タブの名を変える(self, シートid: str, 名の対: list[tuple[str, str]]) -> None: ...  # [(前の名, 新しい名)] を 1 回の頼みで（全部当たるか何も当たらない・前の名が無ければ 見つからない・新しい名が在れば ValueError で何も変えない）
    def タブの並びを変える(self, シートid: str, 並び: list[str]) -> None: ...  # 並びのタブを頭から並びどおりに置く（並びに無いタブはその後ろ・中身は触らない・無いタブは 見つからない）
    def タブを写す(self, シートid: str, 元のタブ: str, 新しい名: str) -> None: ...  # 同じシートの中でタブを丸ごと写し、元のすぐ後ろへ新しい名で置く（値・式・形ごと・元は変えない・元が無ければ 見つからない・新しい名が在れば ValueError で何もしない）
    def タブを消す(self, シートid: str, タブ: str, 読んだ中身: list[list]) -> None: ...  # 既定の口（開く・作り物）では 消せない で止まる。消しを開く で開けた口だけが消す（今の中身が読んだ中身と違えば 版が違う で消さない）
    def 列を消す(self, シートid: str, タブ: str, 列番号: int, 読んだ列: list) -> None: ...  # 既定の口（開く・作り物）では 消せない で止まる。消しを開く で開けた口だけが消す（1 起点。今の列が読んだ列〔見出しから下へ〕と違えば 版が違う で消さない・右の列は 1 つ左へ詰まる。数えて消すのは 数えて列を消す の門）
    def 親を読む(self, file_id: str) -> dict: ...  # {"親": 親の id か None, "ドライブ": 共有ドライブの id か None}（共有ドライブの頭は 親 None・ドライブ＝自分の id。マイドライブの物は ドライブ None・写しを作る が写しの根の置き場を決める）
    def 版の履歴を読む(self, file_id: str) -> list[dict]: ...  # file の版の履歴 [{"いつ": RFC3339, "誰": 書いた人の名か宛名}]（古い順・書いた記録の点検が突き合わせる）


# 読む面＝Drive口 の約束のうち Drive を変えない物（読むだけの口が出す名の正本・ここ 1 か所。使う側で手で写さない）。
# 書く面＝残り（Drive を変える物）。約束に名を足したら、どちらか 1 つの面に必ず入れる（読む面 ∪ 書く面＝約束の全部・重なり無し。
# 外れは 面の外れ が出し、試験が赤にする＝読む物を読む面に入れ忘れて読むだけの口が出さず、点検の部品が落ちるのを先に止める）。
読む面 = ("子を並べる", "名で引く", "表を読む", "タブを並べる", "表をまとめて読む", "ファイルを読む",
          "リンク", "版を読む", "字を読む", "印を読む", "格子を読む", "版の履歴を読む", "セルを読む", "親を読む")
書く面 = ("表へ書く", "表へ足す", "タブを足す", "名を変える", "ファイルを複製する", "ファイルを置く", "ファイルを書き換える",
          "シートを作る", "作ったシートにタブを持たせる", "移す", "印を書く", "フォルダを作る", "行を消す", "格子を広げる",
          "式を書く", "タブを守る", "セルを書く", "タブの名を変える", "タブの並びを変える", "タブを消す", "タブを写す",
          "表へまとめて書く", "行をまとめて消す", "列を消す")


def 約束の名(約束: type | None = None) -> set[str]:
    """約束（既定 Drive口）が持つ method の名（_ で始まる物を除く）。"""
    import inspect
    約束 = Drive口 if 約束 is None else 約束
    return {n for k in 約束.__mro__ if k is not object for n, v in vars(k).items()
            if inspect.isfunction(v) and not n.startswith("_")}


def 面の外れ(約束: type | None = None, 読む: tuple = 読む面, 書く: tuple = 書く面) -> list[str]:
    """読む面 ∪ 書く面 が約束の全部と同じで重なりが無いかを照らし、外れを字で返す（無ければ []）。"""
    名 = 約束の名(約束)
    外れ = [f"どの面にも無い: {n}" for n in sorted(名 - set(読む) - set(書く))]
    外れ += [f"約束に無い: {n}" for n in sorted((set(読む) | set(書く)) - 名)]
    外れ += [f"両方の面に在る: {n}" for n in sorted(set(読む) & set(書く))]
    外れ += [f"同じ面に 2 度: {n}" for 面 in (読む, 書く) for n in sorted({x for x in 面 if 面.count(x) > 1})]
    return 外れ


class 読む口:
    """Drive口 を読むだけに絞る（書く口を持たない）。出す名は 読む面 だけ（手で写さない）。点検・乾いた回し・照らしの道具が包む 1 か所。
    間は実の口が決める（drive口/_google.py の 1 分の枠・429 の打ち直し）＝ここでは数えも待ちもしない。
    下の口がその名を持たない時（古い作り物の 表をまとめて読む など）は AttributeError のまま（まとめて読む が 1 つずつ読む道へ回る）。"""

    def __init__(self, 口) -> None:
        self._口 = 口._口 if isinstance(口, 読む口) else 口   # 2 度包まない

    @property
    def 打った数(self):
        """実の口が Google へ打った数（打ち直し・続きの頁も含む）。数えない口（作り物など）は None。"""
        return getattr(self._口, "打った数", None)

    def __getattr__(self, 名):
        if 名 not in 読む面:
            raise AttributeError(f"読む口は {名} を持たない（Drive へ書かない・読む名は drive口.読む面）")
        return getattr(self._口, 名)


class 開けない(RuntimeError):
    """鍵が無い・読めない・google の module が無い時に、理由つきで止める（鍵の値は訳に入れない）。"""


_上限の訳 = "Google の打てる数の上限（429・Sheets は 1 分に 60 回）に当たり、待って打ち直しても尽きた"


class 上限(RuntimeError):
    """打てる数の上限に当たり、打ち直しが尽きた（口の 1 か所＝_google._実行 だけが上げる）。訳は「上限…時を置いて打ち直す」で
    元の Google の赤を出さない。ふつうの Exception＝使う側の `except Exception` は拾え、書く途中で止まった物の知らせ
    （残った物・書いた物）を出せる。訳を分けたい使う側は `except drive口.上限` を先に置く（段を見る の「段 0/1 の訳」に化けない）。"""

    def __init__(self, 何: str = "") -> None:
        super().__init__(f"{_上限の訳}（{何}）＝時を置いて打ち直す" if 何 else f"{_上限の訳}＝時を置いて打ち直す")


class 上限で書けない(上限):
    """書く頼みで上限に当たり、打ち直しが尽きた＝書けていない（訳に「書けていない」。`except drive口.上限` で一緒に拾える）。"""

    def __init__(self, 何: str = "") -> None:
        RuntimeError.__init__(self, f"{_上限の訳}（{何}）＝書けていない・時を置いて打ち直す" if 何 else f"{_上限の訳}＝書けていない・時を置いて打ち直す")


class 見つからない(KeyError):
    """頼んだ file・シート・タブが無い（実の口は Google の 404 を、作り物は無い id を、この型で上げる）。訳に id・名を入れない。
    KeyError の子＝無い物を KeyError で拾う使う側はそのまま拾える。"""

    def __str__(self) -> str:   # KeyError は訳を repr で出す（'…' で囲う）＝ほかの赤と同じに字のまま
        return str(self.args[0]) if self.args else "頼んだ物が無い"


# 使う側が出す字にそのまま入れてよい赤（パックが組む訳＝id・鍵・URL を入れない決まり）。ほかの物は 訳 が型の名と状態だけにする。
_訳を出してよい赤: tuple[type[BaseException], ...] = ()


def 訳(e: BaseException, 通す: tuple[type[BaseException], ...] = ()) -> str:
    """赤 → 出す字。パックの型の赤（開けない・上限・版が違う・見つからない・消せない）と 通す の型は「型の名: 訳」、
    ほかの物（Google の HttpError は訳に URL とシート・ファイルの id を持つ）は型の名と状態の番号だけ（ImportError は部品の名も）。出す字の訳はここ 1 か所で組む。"""
    if isinstance(e, _訳を出してよい赤 + tuple(通す)):
        return f"{type(e).__name__}: {e}"
    if isinstance(e, ImportError) and e.name:   # 部品（module）の名は id・名前・値でない＝何を入れれば直るかを言う
        return f"{type(e).__name__}（部品 {e.name}）"
    状態 = getattr(getattr(e, "resp", None), "status", None)
    return type(e).__name__ + (f"（状態 {状態}）" if 状態 else "")


class 消せない(PermissionError):
    """既定の口で消しを呼んだ・名指しの表に無い命令が消しを開こうとした。消さずに止める。"""


class 版が違う(RuntimeError):
    """読んだ後にほかの人・ほかの窓が書いた（版か行が読んだ時と違う）。上書き・消しをせず止める。"""


class Googleの物は読めない(ValueError):
    """ファイルを読む に Google の物（application/vnd.google-apps.*）を渡した。Google の物は中身の bytes を持たない＝書き出さずに止める。
    訳は物の種類ごとに 1 つの表（_種類）から引く（スライドにタブの訳を言わない）。種類は 2 つに分ける:
    - 事務所の置き間違い（ドキュメント・シート・スライド・フォーム）: わけ＋直し方（事務所の人が何をどこへ置き直すか）。
      置き直し方がほかの所（例 1 回目が作る組んだ原本）は、受けた側が わけ に自分の直し方を付ける。
    - コードの渡し間違い（フォルダ・ショートカット・ほかの Google の物）: 事務所の人に置き直させない＝「開発の誤り」と言う。"""

    # 種類 → (名, わけ, 事務所の置き間違いか)
    _種類 = {
        "document": ("ドキュメント", "書き出すと 1 枚目のタブしか出さず、2 枚目から黙って落ちる", True),
        "spreadsheet": ("スプレッドシート", "書き出すと 1 枚目のタブしか出さず、2 枚目から黙って落ちる", True),
        "presentation": ("スライド", "字のファイルでなく、書き出すと絵と配置が落ちる", True),
        "form": ("フォーム", "問いの形で中身の字を持たない", True),
        "folder": ("フォルダ", "file でなく入れ物", False),
        "shortcut": ("ショートカット", "file でなく指す先の印", False),
    }
    直し方 = "中身をファイルに保存し（決まりは .md のファイル）、同じフォルダに同じ名で置き直してください（Google の物はそのフォルダから外す）"
    開発の直し方 = "開発の誤り: ファイルを読む に渡す id が違う（タブは 表を読む・丸ごとは ファイルを複製する・フォルダの中は 並べる で読む）"

    def __init__(self, mime: str = "", 何: str = "") -> None:
        self.mime = mime
        self.置き間違いか = self._引く(mime)[2]
        直し = self.直し方 if self.置き間違いか else self.開発の直し方
        super().__init__(self.わけ(mime) + "＝" + 直し + (f"（{何}）" if 何 else ""))

    @classmethod
    def _引く(cls, mime: str) -> tuple[str, str, bool]:
        if mime.startswith("application/vnd.google-apps."):
            return cls._種類.get(mime.rsplit(".", 1)[-1], ("物", "中身の bytes を持たない", False))
        return ("物", "中身の bytes を持たない", False)

    @classmethod
    def わけ(cls, mime: str = "") -> str:
        名, わけ, _ = cls._引く(mime)
        return f"Google の{名}（{mime or '種類が分からない'}）はそのまま読めない（{わけ}）"


class シートは読めない(Googleの物は読めない):
    """ファイルを読む にシートを渡した（書き出しは 1 枚目のタブしか出ない＝黙ってほかのタブを落とす）。読まずに止める。
    コードの直し: タブを読むのは 表を読む（タブの名は 月次/台帳の名 で引く）、丸ごと写すのは ファイルを複製する。
    人に見せる字は Googleの物は読めない の spreadsheet の行（決まりなどの置き場にシートが置かれた時、事務所の人の直し方になる）。"""

    def __init__(self, 何: str = "") -> None:
        super().__init__("application/vnd.google-apps.spreadsheet", 何)




def 字にする(中身: bytes | str) -> str:
    """中身 → 字。BOM を落とし、改行（CRLF・CR）を LF にそろえる。中身を比べる時はこの字で比べる（byte で比べない）。"""
    字 = 中身.decode("utf-8-sig") if isinstance(中身, (bytes, bytearray)) else str(中身)
    return 字.lstrip("\ufeff").replace("\r\n", "\n").replace("\r", "\n")


def 同じ字(a: bytes | str, b: bytes | str) -> bool:
    """改行・BOM の違いだけなら同じと見る。"""
    return 字にする(a) == 字にする(b)


def 同じ行(a: list, b: list) -> bool:
    """表の 1 行どうし: セルを字にし（None は空）、末の空のセルを落として比べる。"""
    def 揃える(r):
        x = [字にする("" if c is None else str(c)) for c in (r or [])]
        while x and x[-1] == "":
            x.pop()
        return x
    return 揃える(a) == 揃える(b)


def 見出しの幅に揃える(格子: list[list]) -> list[list[str]]:
    """表を読む口が返す格子の形の 1 か所（実の口・作り物の口が共に通す）。実の Sheets は行ごとに末の空のセルを落として返す＝同じタブでも
    行の長さが値の有無で変わり、読んだ行と組んだ行（見出しの幅で埋めた行）を dict(zip(見出し, 行)) で比べると、末が空なだけで違う行に
    見える（締めた人を全員開き直した）。ここで各行の末の空のセルを落とし、1 行目（見出し）の幅まで空の字で埋める。見出しより長い行は
    切らない（見出しの外の値を黙って捨てない）。窓が get_values で読んでパックの口へ渡す格子も、口に入る所でここを通す
    （台帳へ書く の 今のタブ・格子の照らし、台帳の形.行たち など）。使う側は行の長さを揃え直さない（写しを置かない）。"""
    out = []
    for r in (格子 or []):
        x = ["" if c is None else c for c in (r or [])]
        while x and x[-1] == "":
            x.pop()
        out.append(x)
    幅 = len(out[0]) if out else 0
    return [x + [""] * (幅 - len(x)) for x in out]


def 同じ中身(a: list[list], b: list[list]) -> bool:
    """タブの中身どうし（末の空の行を落とし、行は 同じ行 で比べる）。"""
    def 揃える(t):
        t = [list(r or []) for r in (t or [])]
        while t and not any(str(c).strip() for c in t[-1] if c is not None):
            t.pop()
        return t
    x, y = 揃える(a), 揃える(b)
    return len(x) == len(y) and all(同じ行(p, q) for p, q in zip(x, y))


def 範囲(タブ: str, セル: str = "A1:ZZ") -> str:
    """タブの名とセル → Sheets の範囲の字（'タブ'!セル）。タブの名の ' は '' にする（そのままだと範囲が読めない・別のタブを指す）。
    範囲は使う側で f"'{タブ}'!…" と組まず、ここ 1 か所で組む。"""
    return "'" + タブ.replace("'", "''") + "'!" + セル


頼みの上限 = 2_000_000   # Sheets の 1 つの頼みの大きさの上限（byte・Google の決まりの 2MB）。まとめて書く頼みはこれで塊に割る


# file の印（Drive の appProperties）の決まりの正本（ここ 1 か所。作り物の口が照らし、印を書く使う側が大きさを測る）。
# Google の答え: 「Property and app property keys may contain only the letters a-z and A-Z, the numbers 0-9, and the
# characters .!@$%^&*()-_/」＝鍵に日本語を入れると PATCH files が 403 で落ちる（v0.74.0 で本番の Drive へ札が書けなかった）。
# 大きさは鍵と値の UTF-8 の和が 124 bytes まで（越えれば拒まれる）。
印の鍵の字 = frozenset("abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789.!@$%^&*()-_/")
印の上限 = 124


class 印が拒まれる(PermissionError):
    """印の鍵が Google の字の決まりを外れた・鍵と値が上限を越えた（実の Drive は 403 で拒む。作り物も同じ所で拒む）。"""


def 印の外れ(鍵: str, 値: str) -> str | None:
    """印の鍵と値が Drive の決まりを外れていれば訳（鍵の字の外れ・大きさ）を、守っていれば None を返す。"""
    if not 鍵 or not set(鍵) <= 印の鍵の字:
        return "印の鍵は a-z A-Z 0-9 と .!@$%^&*()-_/ だけ（Google は 403 で拒む）"
    if len(鍵.encode("utf-8")) + len(値.encode("utf-8")) > 印の上限:
        return f"印の鍵と値は UTF-8 の和で {印の上限} bytes まで"
    return None


class 読み直しが違う(RuntimeError):
    """書いた後に読み直した値が書いた値と違う（訳に id・値を入れない）。"""


class 途中まで書いた(RuntimeError):
    """塊に割ったまとめ書きが途中で止まった。済んだ数の塊は書けた（書く[済んだ書く数:] から打ち直す）。"""

    def __init__(self, 済んだ数: int, 塊の数: int, 済んだ書く数: int) -> None:
        self.済んだ数, self.塊の数, self.済んだ書く数 = 済んだ数, 塊の数, 済んだ書く数
        super().__init__(f"まとめ書きが {塊の数} 塊のうち {済んだ数} 塊まで済んで止まった"
                         f"＝書く[{済んだ書く数}:] から打ち直す")


def 塊に割る(書く: list[tuple[str, list[list]]], 上限: int | None = None) -> list[tuple[int, int]]:
    """[(範囲, 値)] → 頼みの塊の [(始め, 終わり)]（書く[始め:終わり] が 1 つの頼み）。大きさは JSON の byte で見積もる。
    1 つだけで上限を超える物は ValueError（割っても送れない＝送らずに止める）。"""
    import json
    上限 = 頼みの上限 if 上限 is None else 上限
    頭 = len(json.dumps({"valueInputOption": "RAW", "data": []}).encode())
    塊, 始め, 大きさ = [], 0, 頭
    for i, (r, v) in enumerate(書く):
        n = len(json.dumps({"range": r, "values": v}, ensure_ascii=False, default=str).encode()) + 1
        if 頭 + n > 上限:
            raise ValueError(f"書く物の {i} 番目が 1 つで頼みの上限（{上限} byte）を超える")
        if i > 始め and 大きさ + n > 上限:
            塊.append((始め, i))
            始め, 大きさ = i, 頭
        大きさ += n
    if 書く:
        塊.append((始め, len(書く)))
    return 塊


def 書いた所が同じか(今: list[list], 書いた: list[list]) -> bool:
    """読み直した値（今）が書いた値と同じか。書いた値の行と列の範囲だけを 同じ行 の揃え方で比べる（範囲の外は見ない）。"""
    今 = [list(r or []) for r in (今 or [])]
    for i, 行 in enumerate(書いた or []):
        if not 同じ行(list(行), (今[i] if i < len(今) else [])[:len(行)]):
            return False
    return True


def 行たちを照らす(行たち) -> list[tuple[int, list]]:
    """まとめ消しの [(行番号, 読んだ行)] を照らす: 行番号は 1 以上の int（bool でない）・同じ行を 2 度挙げない。"""
    行たち = [(n, list(r or [])) for n, r in 行たち]
    番号 = [n for n, _ in 行たち]
    if any(isinstance(n, bool) or not isinstance(n, int) or n < 1 for n in 番号):
        raise ValueError("行番号は 1 以上の整数（1 起点）")
    if len(set(番号)) != len(番号):
        raise ValueError("同じ行を 2 度消さない")
    return 行たち


def まとめて読む(口, シートid: str, 範囲たち: list[str]) -> list[list[list[str]]]:
    """同じシートの範囲たちを読む。口が 表をまとめて読む を持てば 1 回の頼み（Sheets の 1 分の枠を範囲の数だけ使わない）・
    持たない口（古い作り物）は 1 つずつ 表を読む。読む道はここ 1 か所（使う側で回さない）。"""
    範囲たち = list(範囲たち)
    f = getattr(口, "表をまとめて読む", None)
    if f is not None:
        return f(シートid, 範囲たち)
    return [口.表を読む(シートid, r) for r in 範囲たち]


新しいタブの格子 = (1000, 26)   # Google が新しいタブに付ける格子（行の数, 列の数）＝これを超えて書く時は先に 格子を広げる


def セルの番地(セル: str) -> tuple[int, int]:
    """A1 のセルの字（"I1"・"AB12"）→ (行, 列)（どちらも 1 起点）。範囲（"A1:B2"）は頭のセルを読む。"""
    頭 = セル.split(":")[0].strip()
    字 = "".join(c for c in 頭 if c.isalpha()).upper()
    数 = "".join(c for c in 頭 if c.isdigit())
    if not 字 or not 数 or 頭.upper() != 字 + 数:
        raise ValueError(f"セルの字が読めない: {セル!r}")
    列 = 0
    for c in 字:
        列 = 列 * 26 + (ord(c) - 64)
    return int(数), 列


def 要る格子(セル: str, 値: list[list]) -> tuple[int, int]:
    """セル を左上に 値 を書くのに要る格子の大きさ (行の数, 列の数)。"""
    行, 列 = セルの番地(セル)
    return 行 + max(len(値), 1) - 1, 列 + max((len(r) for r in 値), default=1) - 1


def 列の字(n: int) -> str:
    """1 起点の列の数 → 列の字（1→A・27→AA）。"""
    字 = ""
    while n > 0:
        n, r = divmod(n - 1, 26)
        字 = chr(65 + r) + 字
    return 字


def 終わりまで(範囲: str, 値: list[list]) -> str:
    """頭のセルだけの範囲（'タ'!A5）に値の終わりを付ける（'タ'!A5:F7）。終わりの在る範囲はそのまま。
    まとめ書きの前の値の照らしと読み直しは渡した範囲だけを読む（Sheets の batchGet と同じ）＝頭のセルだけでは 1 つの
    セルしか照らさない。表へまとめて書く（実の口・作り物）がここ 1 か所で広げる＝使う側で広げない。"""
    頭, _, セル = 範囲.rpartition("!")
    if not 頭 or ":" in セル:
        return 範囲
    行, 列 = 要る格子(セル, 値)
    if (行, 列) == セルの番地(セル):
        return 範囲   # 1 つのセル＝広げる所が無い
    return f"{頭}!{セル}:{列の字(列)}{行}"


def _揃えた行(r: list) -> tuple:
    x = [字にする("" if c is None else str(c)) for c in (r or [])]
    while x and x[-1] == "":
        x.pop()
    return tuple(x)


def _空の行(r: list) -> bool:
    return not any(c.strip() for c in _揃えた行(r))


def 鍵で足す(口, シートid: str, タブ: str, 行たち: list[list], 鍵=None, *, 頭の行数: int = 1,
          試す数: int = 3, 何: str = "", 読んだ表: list[list] | None = None) -> list[list]:
    """共有の表へ行を足す道（2 つの窓が同じ表へ同時に足しても、行を失わず・重ねない）。

    Sheets は「比べて書く」を持たない＝同時に足すのは防げない。決まった勝ち方で後から揃える:
    同じ鍵の行が 2 つ以上なら **いちばん上の行が勝つ**（足す（INSERT_ROWS）は末にしか入らない＝上の行は後から変わらない）。
      1. 足す前に読み、同じ鍵の行が在る: 中身が同じなら足さない・違えば 版が違う（読み直して組み直す）。
      2. 残りを足し、読み戻す。勝った行が自分の行と同じなら、下に重なった同じ中身の行を空にする。
         勝った行が違う（別の窓が先に別の中身を書いた）なら、自分の行を空にして 版が違う。
      3. 空にする前にその行を読み直し、まだ同じ中身の時だけ空にする（別の窓の違う中身の行は空にしない）。
         空にした後に読み戻し、鍵ごとに空でない行が 1 つの時だけ通る。
    行を消さない（消してよい命令は限る）＝空の行が残る。読む側は空の行を飛ばし、行の場所は鍵で引く。
    鍵: 行 → 比べる値（None は行の中身そのもの）。返りは足した行。
    読んだ表: 呼ぶ側が直前に読んだ表（1. の読みに使う＝Sheets の読む枠を足すごとに使わない）。古くても 2. の読み戻しが揃える。"""
    元の鍵 = 鍵 or _揃えた行

    def 鍵(r):   # 鍵の列が空の行（鍵 None）は行の中身そのもので比べる（空の鍵どうしを同じ行と見ない）
        k = 元の鍵(r)
        return ("行", _揃えた行(r)) if k is None else ("鍵", k)
    名 = 何 or f"「{タブ}」"

    def 読む() -> list[list[str]]:
        return [list(r) for r in (口.表を読む(シートid, 範囲(タブ)) or [])]

    def 同じ鍵(g, k) -> list[int]:
        return [i for i in range(頭の行数, len(g)) if not _空の行(g[i]) and 鍵(g[i]) == k]

    今 = [list(r) for r in 読んだ表] if 読んだ表 is not None else 読む()
    足す: list[list] = []
    for r in 行たち:
        k = 鍵(r)
        在る = [今[i] for i in 同じ鍵(今, k)] + [x for x in 足す if 鍵(x) == k]
        if 在る:
            if not 同じ行(在る[0], r):
                raise 版が違う("同じ鍵の行が別の中身で在る（読み直して手順を組み直す）")
            continue
        足す.append(list(r))
    if 足す:
        口.表へ足す(シートid, 範囲(タブ, "A1"), 足す)
    負け = False
    for _ in range(max(試す数, 1)):
        g = 読む()
        空にする: list[tuple[int, list]] = []
        for r in 行たち:
            i_たち = 同じ鍵(g, 鍵(r))
            if not i_たち:
                raise 版が違う("足した行の読み戻しが無い（読み直して手順を組み直す）")
            勝ち = g[i_たち[0]]
            if not 同じ行(勝ち, r):
                負け = True
                空にする += [(i, r) for i in i_たち if 同じ行(g[i], r)]
            else:
                空にする += [(i, r) for i in i_たち[1:] if 同じ行(g[i], r)]
        if not 空にする:
            break
        for i, r in sorted(set((i, tuple(r)) for i, r in 空にする)):
            セル = f"A{i + 1}"
            いま = 口.表を読む(シートid, 範囲(タブ, f"{セル}:ZZ{i + 1}")) or [[]]
            if 同じ行(いま[0] if いま else [], list(r)):
                口.表へ書く(シートid, 範囲(タブ, セル), [[""] * max(len(いま[0]), 1)])
    else:
        raise 版が違う(f"同じ鍵の行が {試す数} 回揃えても重なる（読み直して手順を組み直す）")
    if 負け:
        raise 版が違う("同じ鍵の行を別の窓が先に別の中身で書いた（読み直して手順を組み直す）")
    return 足す


def 開く(*, 鍵の変数名: str = 鍵の変数名の既定, 鍵のファイル: str | None = None,
        代理の人の変数名: str | None = None, 命令: str | None = None) -> Drive口:
    """実の Google Drive を開く。鍵は 鍵のファイル（path）か、環境の変数 鍵の変数名 の中身（サービスアカウントの JSON そのままか、
    その base64。変数が空なら 鍵の変数名 + "_B64" も、それも空なら分けて置いた 鍵の変数名 + "_1"・"_2"・… をつないで読む＝_google.鍵を読む）。代理の人の変数名 を渡すと、その変数の中身（メールの
    宛名）を代理の人にする。鍵が無い・読めない・google の module が無い時は 開けない で止める（訳に鍵の値を入れない）。
    返す口は 書いた記録の口（書く面の全部の書き込みを 9_履歴/書いた記録_<YYYY-MM> に 1 行ずつ残す＝台帳 K21）。
    命令＝記録に書く命令の名（既定は動いている file の repo の根からの path と渡した引数の名）。"""
    from drive口 import _google
    口 = 記録する口(_google.開く(鍵の変数名=鍵の変数名, 鍵のファイル=鍵のファイル, 代理の人の変数名=代理の人の変数名),
                  命令 or 今の命令())
    import atexit
    atexit.register(口.終わりに書き出す)
    return 口


# ── 書いた記録（台帳 K21）────────────────────────────────────────────────
# Drive へ書く口（書く面）を通る全部の書き込みを、事務所の根/9_履歴/書いた記録_<YYYY-MM>（タブ 書いた記録）に 1 行ずつ残す。
# 包むのは 開く の 1 か所（実の口を返す道はここだけ）。書く面の名は 書く面 の表から引く＝約束に書く名を足すと、包みも
# 同じに記録する（面の外れ が表の漏れを止める）。点検は 道具/書いた記録の点検.py が Drive の版の履歴と突き合わせる。
書いた記録の頭 = "書いた記録_"   # 名の形の正本は docs/設計/Drive の型.md §2「口の記録」の行（名を組むのは 書いた記録の名 の 1 か所）
書いた記録のタブ = "書いた記録"
書いた記録の見出し = ("いつ", "命令", "パックの版", "commit", "窓", "操作", "file", "範囲")
窓の変数名たち = ("PAYROLL_窓", "CLAUDE_CODE_REMOTE_SESSION_ID", "CLAUDE_CODE_SESSION_ID")   # 先に在る物を窓の名にする
_作る操作 = ("ファイルを複製する", "ファイルを置く", "シートを作る", "フォルダを作る")   # 返りが新しい file の id
_記録に書かない引数 = ("self", "値", "中身", "読んだ版", "読んだ行", "読んだ中身", "読んだ列", "mime", "書く", "前の値", "行たち")


class 書いた記録を残せない(RuntimeError):
    """書いた記録の置き場（事務所の根）が決まらないまま書き出そうとした・置けなかった（訳に id を入れない）。"""


def 書いた記録の名(今) -> str:
    """書いた記録の本の名（`書いた記録_<YYYY-MM>`・置き場は 事務所の根/9_履歴/・月に 1 冊）。組むのはここ 1 か所。"""
    return f"{書いた記録の頭}{今:%Y-%m}"


def _日本の今():
    from datetime import datetime
    from zoneinfo import ZoneInfo
    return datetime.now(ZoneInfo("Asia/Tokyo"))


def _repoの根():
    from pathlib import Path
    return Path(__file__).resolve().parents[1]


def 今の命令(argv: list[str] | None = None) -> str:
    """動いている命令の名: file の repo の根からの path と、渡した引数の名（--… だけ・値は書かない）。"""
    import sys
    from pathlib import Path
    argv = list(sys.argv if argv is None else argv)
    if not argv:
        return ""
    頭 = Path(argv[0]).resolve() if argv[0] else Path("")
    try:
        名 = str(頭.relative_to(_repoの根()))
    except ValueError:
        名 = 頭.name
    return " ".join([名] + [a.split("=", 1)[0] for a in argv[1:] if a.startswith("--")])


_commit: list[str] = []


def 今のcommit() -> str:
    """パックの commit（短い形・作業の木に手の変更が在れば +変更あり）。git が無い・読めなければ空（1 回だけ読む）。"""
    if not _commit:
        import subprocess
        try:
            c = subprocess.run(["git", "-C", str(_repoの根()), "rev-parse", "--short=12", "HEAD"],
                               capture_output=True, text=True, timeout=10).stdout.strip()
            汚れ = subprocess.run(["git", "-C", str(_repoの根()), "status", "--porcelain", "--untracked-files=no"],
                                capture_output=True, text=True, timeout=10).stdout.strip()
            _commit.append(c + ("+変更あり" if c and 汚れ else ""))
        except Exception:  # noqa: BLE001 — 記録の 1 欄。読めなければ空
            _commit.append("")
        if not _commit[0] and not (_repoの根() / ".git").exists():   # git の無い写し＝取り出す時に git が刻んだ commit
            from 出口.版の口 import 刻んだ印
            _commit[0] = 刻んだ印()[1]
    return _commit[0]


def 今の窓() -> str:
    """書いた窓の名（環境の変数 窓の変数名たち の先に在る物・無ければ空）。"""
    import os
    return next((os.environ[n].strip() for n in 窓の変数名たち if os.environ.get(n, "").strip()), "")


def _記録の所(操作: str, args: tuple, kw: dict, 返り) -> tuple[str, str]:
    """書き込み 1 つ → (file, 範囲)。file は書いた物の id（作る物は作った id）、範囲はほかの引数（値・中身は書かない）。"""
    import inspect
    try:
        引数 = inspect.signature(getattr(Drive口, 操作.lstrip("_"))).bind(None, *args, **kw).arguments
    except (TypeError, AttributeError):
        引数 = {str(i): a for i, a in enumerate(args)} | dict(kw)
    並び = [(k, v) for k, v in 引数.items() if k not in _記録に書かない引数]
    # まとめ書き・まとめ消しは数だけ（範囲・行番号を並べると 1 つのセルが Sheets の上限 5 万字を越え、記録が書けない）
    if isinstance(引数.get("書く"), (list, tuple)):
        並び.append(("範囲の数", len(引数["書く"])))
    if isinstance(引数.get("行たち"), (list, tuple)):
        並び.append(("行の数", len(引数["行たち"])))
    ids = [str(v) for k, v in 並び if k.endswith("id")]
    file = 返り if 操作 in _作る操作 and isinstance(返り, str) else (ids[0] if ids else "")
    # 範囲は名と範囲の字だけ（Drive の id を入れない＝口の一覧.md の決まり）。file の欄だけが id（点検が版の履歴と突き合わせる）
    return file, "・".join(f"{k} {'・'.join(map(str, v)) if isinstance(v, (list, tuple)) else v}"
                          for k, v in 並び if not k.endswith("id"))


class 記録する口:
    """包んだ口の書く面（と隠れた消し _行を消す・_タブを消す・_列を消す）の全部を、書けた後に記録の 1 行にする口。読む面はそのまま渡す。
    行は待ちに積み、置き場（記録の根を決める）が決まった時と命令の終わりに 9_履歴 へ書き出す（途中で書き出して Sheets の書く枠を使わない）。"""

    def __init__(self, 口, 命令: str, *, 時計=None) -> None:
        self._口, self.命令 = 口, 命令
        self._時計 = 時計 or _日本の今
        self._根: str | None = None
        self._待ち: list[tuple] = []   # (今, 行)
        self._本: dict[tuple[str, str], str] = {}   # (根, 名) → 記録の本の id

    def __getattr__(self, 名):
        if 名 in ("_口", "_誰"):   # 包む前（写し・読み戻し）に辿って回り続けない・まだ読んでいない欄は包んだ口へ渡さない
            raise AttributeError(名)
        return getattr(self._口, 名)

    def _誰の欄(self) -> list[str]:
        """命令・パックの版・commit・窓（命令の間は変わらない＝1 回だけ読む）。"""
        if not hasattr(self, "_誰"):
            from 出口.版の口 import パックの版
            self._誰 = [self.命令, パックの版(), 今のcommit(), 今の窓()]
        return self._誰

    def _書いた(self, 操作: str, args: tuple, kw: dict, 返り) -> None:
        今 = self._時計()
        file, 範囲 = _記録の所(操作, args, kw, 返り)
        self._待ち.append((今, [今.isoformat(timespec="seconds"), *self._誰の欄(), 操作.lstrip("_"), file, 範囲]))

    def 記録の根(self) -> str | None:
        return self._根

    def 根を決める(self, 根id: str) -> None:
        """置き場を決める。根が変わった時だけ書き出す（前の根の行は前の根へ・決めた根へ待ちを出す）。同じ根なら何もしない（途中で書き出さない）。"""
        if self._根 == 根id:
            return
        if self._根 is not None and self._待ち:
            self.書き出す()
        self._根 = 根id
        self.書き出す()

    def 待ちの数(self) -> int:
        return len(self._待ち)

    def 書き出す(self) -> None:
        """待ちの行を 9_履歴/書いた記録_<YYYY-MM> へ足し、読み直して足した行が在るか確かめる（月ごとに 足す 1 回と読み直し 1 回）。
        記録の書き込みは記録しない（包んだ口へ直に）。足せない・読み直しで見えない時は待ちを残して止める（行を失わない）。"""
        if not self._待ち:
            return
        if self._根 is None:
            raise 書いた記録を残せない(f"書いた記録の置き場（事務所の根）が決まっていない（待ち {len(self._待ち)} 行）"
                                      "＝drive口.記録の根を決める を書く命令が呼んでいない")
        月たち: dict[str, list] = {}
        for 今, 行 in self._待ち:
            月たち.setdefault(書いた記録の名(今), []).append(行)
        for 名, 行たち in 月たち.items():
            本 = self._記録の本(名)
            self._口.表へ足す(本, 範囲(書いた記録のタブ), 行たち)
            今の行 = self._口.表を読む(本, 範囲(書いた記録のタブ))
            if len(今の行) < len(行たち) or not all(同じ行(a, b) for a, b in zip(今の行[-len(行たち):], 行たち)):
                raise 読み直しが違う(f"書いた記録を足した後に読み直すと {len(行たち)} 行が見えない（待ちを残す）")
            self._待ち = [x for x in self._待ち if 書いた記録の名(x[0]) != 名]

    def _記録の本(self, 名: str) -> str:
        鍵 = (self._根, 名)
        if 鍵 not in self._本:
            from 初期設定 import 型の口
            履歴 = 型の口.名("履歴")
            在る = self._口.名で引く(self._根, 履歴)
            親 = 在る["id"] if 在る else self._口.フォルダを作る(self._根, 履歴)
            本 = self._口.名で引く(親, 名)
            if 本 is None:
                i = self._口.シートを作る(親, 名, [書いた記録のタブ])
                self._口.表へ書く(i, 範囲(書いた記録のタブ, "A1"), [list(書いた記録の見出し)])
            else:
                i = 本["id"]
            self._本[鍵] = i
        return self._本[鍵]

    def 終わりに書き出す(self) -> None:
        """命令の終わり（atexit）に待ちを書き出す。書けなければ標準エラーへ数だけを出す（id を出さない）。"""
        import sys
        try:
            self.書き出す()
        except Exception as e:  # noqa: BLE001 — 終わりの片付け。訳は型の名だけ
            print(f"書いた記録を残せない: {len(self._待ち)} 行（{訳(e, (書いた記録を残せない,))}）", file=sys.stderr)


def _包む(操作: str):
    def 書く(self, *args, **kw):
        返り = getattr(self._口, 操作)(*args, **kw)
        self._書いた(操作, args, kw, 返り)
        return 返り
    書く.__name__ = 操作
    return 書く


for _名 in 書く面 + ("_行を消す", "_タブを消す", "_行をまとめて消す", "_列を消す"):
    setattr(記録する口, _名, _包む(_名))
del _名


def 記録する口を探す(口) -> 記録する口 | None:
    """包みの中（_消せる口・読む口など ._口 で包む物）を辿り、書いた記録の口を返す（無ければ None）。"""
    for _ in range(10):
        if isinstance(口, 記録する口):
            return 口
        口 = vars(口).get("_口") if hasattr(口, "__dict__") else None
        if 口 is None:
            return None
    return None


def 記録の根を決める(口, 根id: str) -> None:
    """書いた記録を置く事務所の根を決める（事務所の物 を引く 1 か所・写しを作る が呼ぶ）。記録しない口（作り物を直に渡した試験）は何もしない。"""
    r = 記録する口を探す(口)
    if r is not None:
        r.根を決める(根id)


# 消しは既定で閉じる。開いてよい命令（repo の根からの path）と、その命令が開く消しの口の名の表＝正本はここ 1 か所。
# 足すのはオーナーの同意を取った時だけ（消しは戻せない操作＝核 §1）。表に無い命令の名で開けば 消しを開く が止める。
消してよい命令: dict[str, frozenset[str]] = {
    # パックで書いた行をパックで消す（2026-12-11 オーナー同意）。前の版で外した列を、値が全部移した先に在ると数えてから消す
    # （2026-12-14 オーナー同意＝列）。型.json の 畳んだタブ のうち行の無いタブを消す（2026-12-14 オーナー同意＝6_つなぎ）
    "月次/書く手順を当てる.py": frozenset({"行を消す", "列を消す", "タブを消す"}),
}


def 消さない(名: str) -> None:
    """既定の口の消しの口の中身: 消さずに 消せない で止める。"""
    raise 消せない(f"既定の Drive の口では {名} を呼べない（消しは既定で閉じる）。"
                   f"消すのは drive口.消してよい命令 の表に在る命令が drive口.消しを開く で名指しで開けた時だけ")


class _消せる口:
    """消しを開く の返り: 包んだ口の呼び出しをそのまま渡し、表で開けた消しの口だけを包んだ口の隠れた消し（_行を消す・_タブを消す・_列を消す）へつなぐ。"""

    def __init__(self, 口, 命令: str, 開ける: frozenset[str]) -> None:
        self._口, self.命令, self._開ける = 口, 命令, 開ける

    def 行を消す(self, シートid: str, タブ: str, 行番号: int, 読んだ行: list) -> None:
        if "行を消す" not in self._開ける:
            消さない("行を消す")
        self._口._行を消す(シートid, タブ, 行番号, 読んだ行)

    def 行をまとめて消す(self, シートid: str, タブ: str, 行たち: list[tuple[int, list]]) -> None:
        if "行を消す" not in self._開ける:   # まとめ消しは 行を消す の開けで開く（表に別の名を足さない）
            消さない("行を消す")
        self._口._行をまとめて消す(シートid, タブ, 行たち)

    def タブを消す(self, シートid: str, タブ: str, 読んだ中身: list[list]) -> None:
        if "タブを消す" not in self._開ける:
            消さない("タブを消す")
        self._口._タブを消す(シートid, タブ, 読んだ中身)

    def 列を消す(self, シートid: str, タブ: str, 列番号: int, 読んだ列: list) -> None:
        if "列を消す" not in self._開ける:
            消さない("列を消す")
        self._口._列を消す(シートid, タブ, 列番号, 読んだ列)

    def __getattr__(self, 名):
        return getattr(self._口, 名)


def 消しを開く(口: Drive口, 命令: str) -> Drive口:
    """名指しの命令だけが、口の消しを開ける。命令＝呼ぶ file の repo の根からの path（例 "道具/片付け.py"）。
    表（消してよい命令）に無い命令は 消せない で止める。返す口は、表でその命令に開けた消しの口だけを消せ、ほかは元の口のまま。"""
    開ける = 消してよい命令.get(命令)
    if 開ける is None:
        raise 消せない(f"消しを開いてよい命令の表（drive口.消してよい命令）に「{命令}」が無い＝消しを開かない")
    if isinstance(口, _消せる口):
        口 = 口._口
    return _消せる口(口, 命令, 開ける)


def 数えて消す(口: Drive口, シートid: str, タブ: str, 行たち: list[tuple[int, list]], *, 鍵の列: str) -> dict[str, tuple[int, int]]:
    """行を消す門＝消すのと数えるのはここ 1 か所。消す前と後にタブを読み、鍵の列（例 顧客ID）の値ごとの行の数を
    {鍵: (古い数, 新しい数)} で返す。行たち＝[(行番号, 読んだ行)]（行をまとめて消す と同じ・読んだ行と今が違えば 版が違う で消さない）。
    消せるのは 消しを開く で開けた口だけ（既定の口は 消さない で止まる）。見出しに鍵の列が無い・1 つでない時は消さずに止める。
    消した後の数が 古い数 − その鍵で消した行の数 と合わなければ 読み直しが違う（消しは戻せない＝数の違いを返さず止めて人が確かめる）。"""
    def 数える(格子: list[list]) -> tuple[int, dict[str, int]]:
        頭 = [str(c).strip() for c in (格子[0] if 格子 else [])]
        if 頭.count(鍵の列) != 1:
            raise 版が違う("見出しに鍵の列が 1 つでない＝数えられないので消さない")
        i = 頭.index(鍵の列)
        数: dict[str, int] = {}
        for r in 格子[1:]:
            if any(str(c).strip() for c in r if c is not None):
                k = str(r[i]).strip() if len(r) > i and r[i] is not None else ""
                数[k] = 数.get(k, 0) + 1
        return i, 数

    i, 前 = 数える(口.表を読む(シートid, 範囲(タブ)))
    減る: dict[str, int] = {}
    for _, 行 in 行たち:
        k = str(行[i]).strip() if len(行) > i and 行[i] is not None else ""
        減る[k] = 減る.get(k, 0) + 1
    if 行たち:
        口.行をまとめて消す(シートid, タブ, sorted(行たち, key=lambda t: -t[0]))   # 下の行から（上を先に消すと番号がずれる）
    _, 後 = 数える(口.表を読む(シートid, 範囲(タブ)))
    out = {k: (前.get(k, 0), 後.get(k, 0)) for k in sorted(set(前) | set(後))}
    違い = [k for k, (o, n) in out.items() if n != o - 減る.get(k, 0)]
    if 違い:
        raise 読み直しが違う(f"「{タブ}」を消した後の行の数が 消す前 − 消した数 と合わない（{鍵の列} {len(違い)} 件）＝人が確かめる")
    return out


def 列の値(格子: list[list], i: int) -> list[str]:
    """格子の i 列目（0 起点）を見出しから下へ字で（None・足りないセルは空・末の空は落とす）。列を消す の 読んだ列 の形。"""
    x = [字にする("" if (len(r) <= i or r[i] is None) else str(r[i])) for r in (格子 or [])]
    while x and x[-1].strip() == "":
        x.pop()
    return x


def 移した先の字(移した先) -> str:
    """移した先（同じタブの列の名・または別のタブの行の形）→ 訳に出す字。"""
    if isinstance(移した先, dict):
        そろえ = "・".join(f"{k}＝{v}" for k, v in (移した先.get("そろえる") or {}).items())
        return f"{移した先.get('タブ')} の {そろえ} の行の {移した先.get('値の列')}"
    return str(移した先)


def _先の行の印(先: dict, 先の格子) -> set[tuple]:
    """別のタブの行の形の移した先 → その表で そろえる が全部合い 値の列 が空でない行の、合わせる の先の列の値の組の集まり。
    見出しに 合わせる の先の列・そろえる の列・値の列 が 1 つずつ無ければ 版が違う（数えられない＝消さない）。"""
    合わせる, そろえる, 値の列 = 先.get("合わせる"), 先.get("そろえる", {}), 先.get("値の列")
    if not isinstance(合わせる, dict) or not 合わせる or not isinstance(そろえる, dict) or not isinstance(値の列, str) or not 値の列:
        raise 版が違う(f"移した先 {先!r} は タブ・合わせる・そろえる・値の列 を持つ形でない＝数えられないので消さない")
    if not 先の格子:
        raise 版が違う(f"移した先「{先.get('タブ')}」の表が無い＝数えられないので消さない")
    頭 = [str(c).strip() for c in 先の格子[0]]
    要る = list(合わせる.values()) + list(そろえる) + [値の列]
    if any(頭.count(c) != 1 for c in 要る):
        raise 版が違う(f"移した先「{先.get('タブ')}」の見出しに {'・'.join(要る)} が 1 つずつでない＝数えられないので消さない")
    def セル(r, c):
        n = 頭.index(c)
        return "" if (len(r) <= n or r[n] is None) else str(r[n]).strip()
    return {tuple(セル(r, c) for c in 合わせる.values()) for r in 先の格子[1:]
            if セル(r, 値の列) and all(セル(r, k) == str(v) for k, v in そろえる.items())}


def 古い列を数える(格子: list[list], 列名: str, 移した先, *, 鍵の列: str | None = None, 先の格子=None) -> dict:
    """前の版で外した列（列名）の値が、全部 移した先 に在るかを数える。移した先 は 2 つの形:
    字＝同じタブの列の名（同じ行で 列名 に値が在れば 移した先 にも値が在る）。
    {"タブ", "合わせる": {この表の列: 先の表の列}, "そろえる": {先の表の列: 値}, "値の列"}＝別のタブ（先の格子）の行（この行の 合わせる の
    列の値と同じ値を持ち・そろえる が全部合い・値の列 が空でない行が先の表に在る。例 マスタ「社員」の外した決まりの列 → 計算のルール の
    段＝人・対象＝その人・項目＝その列の名 の行）。
    純な数え＝手順を組む段（質問と回答 の口）と消す門（数えて列を消す）が同じ数えを使う 1 か所。
    返り {"列": 0 起点の位置 か None, "移した先の列", "前の列": 列の値, "数え": {鍵: {"値の在る行", "移した先も在る行", "合わない行": [1 起点の行番号]}}, "合わない行の数"}。
    鍵の列が見出しに在れば鍵ごと、無ければ "" 1 つに数える。列名 が見出しに無ければ 列 None（消す物が無い）。
    見出しに 列名・移した先（別のタブの時は 合わせる の列）が 2 つ以上・無い時は 版が違う（数えられない＝消さない）。"""
    頭 = [str(c).strip() for c in (格子[0] if 格子 else [])]
    if 頭.count(列名) == 0:
        return {"列": None, "移した先の列": None, "前の列": [], "数え": {}, "合わない行の数": 0}
    def セル(r, n):
        return "" if (n is None or len(r) <= n or r[n] is None) else str(r[n]).strip()
    if isinstance(移した先, dict):
        印 = _先の行の印(移した先, 先の格子)
        元 = list((移した先.get("合わせる") or {}).keys())
        if 頭.count(列名) != 1 or any(頭.count(c) != 1 for c in 元):
            raise 版が違う(f"見出しに「{列名}」と {'・'.join(元)} が 1 つずつでない＝数えられないので消さない")
        位置 = [頭.index(c) for c in 元]
        j = None
        def 先に在る(r):
            return tuple(セル(r, n) for n in 位置) in 印
    else:
        if 頭.count(列名) != 1 or 頭.count(移した先) != 1:
            raise 版が違う(f"見出しに「{列名}」と移した先「{移した先}」が 1 つずつでない＝数えられないので消さない")
        j = 頭.index(移した先)
        def 先に在る(r):
            return bool(セル(r, j))
    i = 頭.index(列名)
    k = 頭.index(鍵の列) if 鍵の列 and 頭.count(鍵の列) == 1 else None
    数え: dict[str, dict] = {}
    for 行番号, r in enumerate(格子[1:], start=2):
        if not セル(r, i):
            continue
        d = 数え.setdefault(セル(r, k), {"値の在る行": 0, "移した先も在る行": 0, "合わない行": []})
        d["値の在る行"] += 1
        if 先に在る(r):
            d["移した先も在る行"] += 1
        else:
            d["合わない行"].append(行番号)
    return {"列": i, "移した先の列": j, "前の列": 列の値(格子, i), "数え": dict(sorted(数え.items())),
            "合わない行の数": sum(len(d["合わない行"]) for d in 数え.values())}


def 数えて列を消す(口: Drive口, シートid: str, タブ: str, 列名: str, 前の列: list, *, 移した先,
                 鍵の列: str | None = None) -> dict:
    """列を消す門＝前の版で外した列を消すのと数えるのはここ 1 か所。消す前にタブを読み、
    ① 見出しに 列名 が 1 つ・② その列が 前の列（手順を組んだ時に読んだ列）と同じ・③ 値の在る行が全部 移した先 にも値を持つ、
    の全部が合う時だけ消す（どれか外れれば 版が違う で消さない）。消した後に読み直し、見出しに 列名 が無い・行の数が同じ・
    移した先 の列が消す前と同じ・ほかの列の中身が消す前から 列名 を抜いた物と同じ・移した先 が別のタブならそのタブの中身が消す前と同じ
    でなければ 読み直しが違う（消しは戻せない＝人が確かめる）。
    消せるのは 消しを開く で「列を消す」を開けた口だけ。返り＝古い列を数える の数え（消す前）と行の数。"""
    if isinstance(移した先, dict) and 移した先.get("タブ") == タブ:
        raise 版が違う(f"移した先が消すタブ「{タブ}」と同じ＝別のタブの行の形は別のタブだけ（同じタブは列の名で渡す）")
    前 = 口.表を読む(シートid, 範囲(タブ))
    先の前 = 口.表を読む(シートid, 範囲(移した先["タブ"])) if isinstance(移した先, dict) else None
    数 = 古い列を数える(前, 列名, 移した先, 鍵の列=鍵の列, 先の格子=先の前)
    if 数["列"] is None:
        raise 版が違う(f"見出しに「{列名}」が無い＝消す物が無い（もう消えた・名が変わった）。組み直す")
    if 数["前の列"] != 列の値([[c] for c in 前の列], 0):
        raise 版が違う(f"「{列名}」の列が手順を組んだ時と違う＝消さない。組み直す")
    if 数["合わない行の数"]:
        raise 版が違う(f"「{列名}」に値が在り「{移した先の字(移した先)}」が空の行が {数['合わない行の数']} 行ある＝消さない")
    i = 数["列"]
    口.列を消す(シートid, タブ, i + 1, 数["前の列"])
    後 = 口.表を読む(シートid, 範囲(タブ))
    頭 = [str(c).strip() for c in (後[0] if 後 else [])]
    抜いた = [list(r[:i]) + list(r[i + 1:]) for r in 前]
    先の後 = 口.表を読む(シートid, 範囲(移した先["タブ"])) if isinstance(移した先, dict) else None
    if 列名 in 頭 or not 同じ中身(後, 抜いた) or (先の前 is not None and not 同じ中身(先の後, 先の前)):
        raise 読み直しが違う(f"「{タブ}」の「{列名}」を消した後の中身が 消す前からその列を抜いた物と違う＝人が確かめる")
    return {"数え": 数["数え"], "値の在る行": sum(d["値の在る行"] for d in 数["数え"].values()),
            "行の数": sum(1 for r in 前[1:] if any(str(c).strip() for c in r if c is not None))}


def 行の無いタブか(格子: list[list]) -> bool:
    """格子の 2 行目より下に値が 1 つも無いか（空のタブ・見出しだけのタブ＝移し済みの印）。消す手順を組む段と消す門が同じ見方を使う 1 か所。"""
    return not any(str(c).strip() for r in (格子 or [])[1:] for c in (r or []) if c is not None)


def 行の無いタブを消す(口: Drive口, シートid: str, タブ: str, 読んだ中身: list[list]) -> dict:
    """畳んだタブを消す門＝消すのはここ 1 か所。消す前にタブを読み、中身が 読んだ中身（手順を組んだ時に読んだ物）と同じ・
    2 行目より下に値が無い（行の無いタブか）の両方が合う時だけタブを丸ごと消す（どれか外れれば 版が違う で消さない）。
    どのタブを消してよいか（型.json の 畳んだタブ）は手順を当てる側が照らす。消した後にタブの並びを読み直し、そのタブが無い・
    ほかのタブが消す前と同じでなければ 読み直しが違う（消しは戻せない＝人が確かめる）。
    消せるのは 消しを開く で「タブを消す」を開けた口だけ。返り {"見出し": 消したタブの見出し}。"""
    前 = 口.表を読む(シートid, 範囲(タブ))
    if not 同じ中身(前, 読んだ中身):
        raise 版が違う(f"「{タブ}」の中身が手順を組んだ時と違う＝消さない。組み直す")
    if not 行の無いタブか(前):
        raise 版が違う(f"「{タブ}」に行が残っている＝消さない（移す先へ移してから組み直す）")
    並び = [t for t in 口.格子を読む(シートid) if t != タブ]
    口.タブを消す(シートid, タブ, 前)
    後 = list(口.格子を読む(シートid))
    if タブ in 後 or sorted(後) != sorted(並び):
        raise 読み直しが違う(f"「{タブ}」を消した後のタブの並びが 消す前からそのタブを抜いた物と違う＝人が確かめる")
    return {"見出し": 見出しの字(前)}


def 見出しの字(格子: list[list]) -> list[str]:
    """格子の 1 行目 → 見出しの字の並び（None は空・前後の空白を落とし、末の空のセルは落とす）。"""
    頭 = [字にする("" if c is None else str(c)).strip() for c in ((格子[0] if 格子 else []) or [])]
    while 頭 and 頭[-1] == "":
        頭.pop()
    return 頭


def 足す列を見る(格子: list[list], 列たち: list[str]) -> dict:
    """在るタブの見出しの終わりへ 列たち を足せるかを見る（純・Drive を開かない）。手順を組む段（質問と回答 の口）と足す門
    （見出しへ列を足す）が同じ見方を使う 1 か所。返り {"見出し": 今の見出し, "位置": 足す頭の列（0 起点）}。
    足せない時は 版が違う: 列たち が空・同じ名が 2 度・空の名・見出しに既に在る・見出しが無い（空のタブは見出しを上から書く道）・
    足す所（見出しの終わりより右）のどこかの行に値が在る（見出しの無い列の値＝何の列か分からない値の上に名を付けない）。"""
    列たち = [str(c).strip() for c in (列たち or [])]
    if not 列たち or any(not c for c in 列たち) or len(set(列たち)) != len(列たち):
        raise 版が違う(f"足す列 {列たち!r} は空でない名を 1 つずつ並べる")
    頭 = 見出しの字(格子)
    if not 頭:
        raise 版が違う("見出しの無いタブには列を足さない（空のタブは見出しを上から書く）")
    在る = [c for c in 列たち if c in 頭]
    if 在る:
        raise 版が違う(f"見出しに {'・'.join(在る)} が既に在る＝足す物が無い（組み直す）")
    j = len(頭)
    値の在る行 = [n for n, r in enumerate(格子[1:], start=2)
                 if any(str(c).strip() for c in (r or [])[j:] if c is not None)]
    if 値の在る行:
        raise 版が違う(f"見出しの終わりより右の列に値の在る行が {len(値の在る行)} 行ある（{値の在る行[0]} 行目から）＝何の列か分からない値の上に名を付けない")
    return {"見出し": 頭, "位置": j}


def 見出しへ列を足す(口: Drive口, シートid: str, タブ: str, 列たち: list[str], 前の見出し: list) -> dict:
    """在るタブへ型の列を足す門＝足すのはここ 1 か所。足す前にタブを読み、見出しが 前の見出し（手順を組んだ時に読んだ見出し）と同じ・
    足す列が見出しに無い・足す所に値が無い（足す列を見る）の全部が合う時だけ、見出しの終わりの右へ列の名を書く（格子が狭ければ先に広げる）。
    値の行は書かない（足した列は空＝値は書く手順が後から名の列へ書く）。並べ替え・消し・名の書き換えはしない。
    書いた後に読み直し、見出しが 前の見出し＋列たち・2 行目より下が書く前と同じでなければ 読み直しが違う。返り {"位置", "列たち", "行の数"}。"""
    前 = 口.表を読む(シートid, 範囲(タブ))
    見 = 足す列を見る(前, 列たち)
    前の = [字にする("" if c is None else str(c)).strip() for c in (前の見出し or [])]
    while 前の and 前の[-1] == "":
        前の.pop()
    if 見["見出し"] != 前の:
        raise 版が違う(f"「{タブ}」の見出しが手順を組んだ時と違う＝足さない。組み直す")
    列たち = [str(c).strip() for c in 列たち]
    j, n = 見["位置"], len(列たち)
    行の数, 列の数 = (口.格子を読む(シートid).get(タブ) or (0, 0))
    if 列の数 < j + n:
        口.格子を広げる(シートid, タブ, max(行の数, 1), j + n)
    口.表へ書く(シートid, 範囲(タブ, f"{列の字(j + 1)}1:{列の字(j + n)}1"), [列たち])
    後 = 口.表を読む(シートid, 範囲(タブ))
    if 見出しの字(後) != 見["見出し"] + 列たち or not 同じ中身(後[1:], 前[1:]):
        raise 読み直しが違う(f"「{タブ}」へ列を足した後の中身が 足す前の見出しに列を足した物と違う＝人が確かめる")
    return {"位置": j, "列たち": 列たち,
            "行の数": sum(1 for r in 前[1:] if any(str(c).strip() for c in r if c is not None))}


# 根の id を出す字の全部から伏せる（drive口 を import した process の標準出力・標準エラーを 1 回だけ包む。正本は drive口/根を伏せる.py）
from drive口 import 根を伏せる as _根を伏せる  # noqa: E402

_根を伏せる.包む()

# 出す字にそのまま入れてよい赤の表（1 つ）。札が取れない は札を持つ窓と時刻を言う（id を持たない）＝止まった訳に持ち主を出す。
# 書く窓の札 は drive口 を関数の中でだけ読む＝ここで読んでも輪にならない。
from drive口.書く窓の札 import 札が取れない as _札が取れない  # noqa: E402

_訳を出してよい赤 = (開けない, 上限, 版が違う, 見つからない, 消せない, Googleの物は読めない, _札が取れない)
