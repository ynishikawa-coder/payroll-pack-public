"""出口/出す.py の main を、作り物の Drive（drive口 の 事務所の根の 管理表 の 置き場 の表と、会社の 1_決まり・2_マスタ・
台帳_<年>・3_月ごと/<月>/2_出す物・9_履歴）の上で 1 命令で通す試験。値は全部作り物（実の id・会社の名を持たない）。

防ぐ故障: drive口.置き場.会社の置き場 が返す物の名（2_マスタ・台帳_<年>・管理表・1_決まり・3_月ごと）と
  出す.py が読む鍵（マスタ・台帳・事務所・給与のルール・作業のルール・質問と回答・2_出す物）が食い違い、本物の置き場の表から
  1 命令で読む→回す→書く が「置き場: … が無い」で必ず止まる。月のフォルダが 1 つに決まらないのに選んで書く。
回すは作り物（tests/出す/test_出す.py の 回す口）。
"""
import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import test_出す as 元  # noqa: E402

from drive口.作り物 import 作り物のDrive  # noqa: E402
from 初期設定 import 型の口  # noqa: E402
from 月次 import 月の表 as 月の字  # noqa: E402
from 管理表 import 管理表 as 表  # noqa: E402  管理表の Drive のタブの名（例 1_月の表）
import 作り物の顧客ID as 顧客  # noqa: E402
from 作り物のDriveの版 import 写しの行, 版の行, 版を置く  # noqa: E402

手, 出す = 元.手, 元.出す


一覧の頭 = 型の口.見出し("管理表", "会社")
置き場の頭 = 型の口.見出し("管理表", "置き場")
既定の頭 = 型の口.見出し("管理表", "既定")

# 事務所のルール.md の給与ソフトの形（作り物）。共通の形と、作り物の他社の小見出しが上書きする鍵の欄
事務所のルールの字 = """# 事務所のルール（作り物）

## 1 給与ソフトと取り込みの形

何を書くか: 作り物の説明（- 説明の箇条書きは読まない）。
- 名: 作り物の給与ソフト
- 鍵の欄: 作り物の番号
- 文字コード: utf-8
- 渡し方: 表
- 委託も取り込む: いいえ

### 作り物の他社

- 鍵の欄: 作り物の他社の番号

## 2 事務所の既定

- 名: 読まない作り物
"""


def _行(頭, **値):
    return [値.get(c, "") for c in 頭]


def _表を置く(d, 本id: str, シート: str, タブ: str, 頭: list, 行たち=()) -> None:
    """型のシートとタブ（役の名）→ Drive のタブの名（型の口.タブの名）で見出しと行を置く（名を直に書かない）。"""
    名 = 型の口.タブの名(シート, タブ)
    d.物[本id]["タブ"].setdefault(名, [])   # 支度は作り物の中へ直にタブを足す（作り物の 表へ書く は無いタブで止まる）
    d.表へ書く(本id, f"'{名}'!A1", [list(頭), *[list(r) for r in 行たち]])


def _事務所(月のフォルダ=("2099.01支給（12月分）",), *, 前の年=False, 前の置き場の質問と回答=False, 事務所のルール=事務所のルールの字,
           年=2099, 会社の値=None):
    """型 41 の木: 事務所の根の直下に 管理表（既定・会社・置き場のタブも持つ）・マスタ・マスタの変更の記録・質問と回答（3 タブ 問い・答え・振り分け）、
    会社の組の下に 1_決まり（給与のルール・作業のルール）・台帳_<年>・3_月ごと・9_履歴。タブは型の Drive の名（1_社員 など）。
    前の置き場の質問と回答=True は型 41 より前の置き場（1_決まり/質問と回答）にも本を置く（出す.py が読まない事の見張り）。
    会社の値: {"マスタ": {役: [{内の列: 値}]}, "台帳": {役: 格子}, "給与のルール": 字, "作業のルール": 字,
    "質問と回答": 初期設定/質問と回答.py の 表（作り物の Drive の 3 タブへ型の見出しと行で置き、出す.py が本物の読む口で読む）}
    （作り物の自社の行・Drive の列へは型の口の読み替えで直す。無ければ見出しだけ・md は「作り物」）。"""
    値 = 会社の値 or {}
    換 = 型の口.Driveの列の読み替え(型の口.名("マスタ"))
    d = 作り物のDrive()
    根 = d.根を作る()
    管理 = d.シートを作る(根, 型の口.Driveの名("管理表"), [元.月のタブ, 表.Driveのタブ("出した物")])
    月の行たち = []   # 月の表の行を起こすのは ①の道具＝支度で置く（①〜⑤ 済み・⑥ は 出す が書く）
    for m in dict.fromkeys(f.split("（")[0] for f in (手.月, *月のフォルダ)):
        行 = dict(zip(元.月の見出し, 元.月の行()))
        行.update(支給年月=月の字.支給年月(m), 会社=手.会社)
        月の行たち.append([行[k] for k in 元.月の見出し])
    d.表へ書く(管理, f"'{元.月のタブ}'!A1", [元.月の見出し, *月の行たち])
    d.表へ書く(管理, f"'{表.Driveのタブ('出した物')}'!A1", [元.出した物の見出し])
    ids = {}
    マ = 型の口.名("マスタ")
    for t in 型の口.マスタのタブたち():   # マスタは事務所に 1 冊（変更の記録 だけ別の本）・行は顧客ID で絞られる
        本 = 型の口.タブの本(マ, t)
        if 本 not in ids:
            ids[本] = d.シートを作る(根, 本)
        頭 = 型の口.Driveの見出し(マ, t)
        if "マスタ" not in 値:
            _表を置く(d, ids[本], マ, t, 頭, [_行(頭, 顧客ID=c, 社員ID="1") for c in (顧客.自社, 顧客.他社)])
            continue
        行たち = [{**{換.get(k, k): v for k, v in r.items()}, "顧客ID": 顧客.自社} for r in 値["マスタ"].get(t, ())]
        頭 = [*頭, *dict.fromkeys(k for r in 行たち for k in r if k not in 頭)]
        _表を置く(d, ids[本], マ, t, 頭, [_行(頭, **r) for r in 行たち])
    ids["質問と回答"] = _質問と回答を置く(d, 根, 値.get("質問と回答"))
    if 事務所のルール is not None:
        ids["事務所のルール"] = d.ファイルを置く(根, 型の口.Driveの名("事務所のルール"), 事務所のルール.encode(), "text/markdown")
    組 = d.フォルダを作る(d.フォルダを作る(根, 型の口.名("会社たち")), "作り物の組")
    ids.update({x: d.フォルダを作る(組, 型の口.名(x)) for x in ("決まり", "月ごと", "履歴")})
    台帳 = 型の口.名("台帳")
    年たち = (年, 年 - 1) if 前の年 else (年,)
    for y in 年たち:
        ids[y] = d.シートを作る(組, 型の口.台帳の名(y))
        for t in _台帳の持ち主のタブ():
            格子 = _同居の格子(t, 値.get("台帳", {}) if y == 年 else {})
            _表を置く(d, ids[y], 台帳, t, 格子[0], 格子[1:])
    for k in ("給与のルール", "作業のルール"):
        ids[k] = d.ファイルを置く(ids["決まり"], 型の口.名(k), 値.get(k, "作り物").encode(), "text/markdown")
    if 前の置き場の質問と回答:   # 型 41 より前の置き場（会社の 1_決まり の子）にも同じ名の本が在る（読まない事の見張り）
        d.シートを作る(ids["決まり"], 型の口.名("質問と回答"))
    for 月 in 月のフォルダ:
        m = d.フォルダを作る(ids["月ごと"], 月)
        for 名 in 型の口.物たち("月の物"):
            ids[f"{月}/{名}"] = d.フォルダを作る(m, 名)
    行 = [("会社の根", 組), *[(型の口.名(x), ids[x]) for x in ("決まり", "月ごと", "履歴")],
          *[(型の口.台帳の名(y), ids[y]) for y in 年たち]]
    d.物[管理]["タブ"].update({   # 型 39: 事務所の物は根の直下。既定・会社・置き場は管理表のタブ
        型の口.タブの名("管理表", "既定"): [既定の頭],
        型の口.タブの名("管理表", "会社"): [一覧の頭, _行(一覧の頭, 顧客ID=顧客.自社, 会社=手.会社, 組="作り物の組"),
                                                _行(一覧の頭, 顧客ID=顧客.他社, 会社="作り物の他社", 組="作り物の組2")],
        型の口.タブの名("管理表", "置き場"): [置き場の頭, *[_行(置き場の頭, 顧客ID=顧客.自社, 会社=手.会社, 組="作り物の組", 物=物, ID=i)
                               for 物, i in 行]]})
    版を置く(d, 管理)   # パックと同じ版の Drive（版が違えば 事務所の物 が止める）
    return d, 根, {**ids, "管理表": 管理}


def _質問と回答を置く(d, 根: str, 表=None) -> str:
    """事務所の根の直下に 質問と回答 の本（3 タブ・型の見出し）を作り、表（無ければ行なし）の行を型の列で置く → 本の id。
    読む側は出す.py の _質問と回答を読む（本物の drive口 の 表を読む・タブを並べる と 初期設定/質問と回答.py の 読む）。"""
    from 初期設定 import 質問と回答 as 問答
    本 = d.シートを作る(根, 問答.ファイル(), [問答.Driveのタブ(t) for t in 問答.タブたち])
    行たち = {"問い": getattr(表, "問いたち", ()), "答え": getattr(表, "答えたち", ()), "振り分け": getattr(表, "振り分けたち", ())}
    from types import SimpleNamespace

    def 形(t, x):   # 月次_試験の例 の行は dict（無い列は空）・初期設定/質問と回答.py の形はそのまま
        return SimpleNamespace(**{k: x.get(k, "") for k in 問答._列[t]}) if isinstance(x, dict) else x
    for t in 問答.タブたち:
        d.表へ書く(本, f"'{問答.Driveのタブ(t)}'!A1", [問答.見出し(t), *[問答._行の値(t, 形(t, x)) for x in 行たち[t]]])
    return 本


def _同居の格子(持ち主: str, 格子たち: dict) -> list:
    """Drive の 1 つのタブの格子。型の「同じタブ」で 持ち主 のタブに同居する役（締めの記録）があれば、本物の台帳（書く口
    月次/台帳へ書く.py）と同じく見出しは和の見出し（台帳の形.Driveのタブの見出し）で、行は役ごとに別の行。
    格子たち: {役: 格子}（役ごとの見出しの格子。無い役は行なし）。"""
    from 月次 import 年の台帳を起こす as 年, 台帳の形 as 形
    台帳 = 型の口.名("台帳")
    役たち = [持ち主, *[t for t in 年.台帳のタブ if 型の口.タブ(台帳, t).get("同じタブ") == 持ち主]]
    if len(役たち) == 1:
        return [list(x) for x in (格子たち.get(持ち主) or [型の口.見出し(台帳, 持ち主)])]
    頭 = 形.Driveのタブの見出し(持ち主)
    行たち = []
    for t in 役たち:
        g = 格子たち.get(t) or [型の口.見出し(台帳, t)]
        行たち += [[dict(zip(g[0], r)).get(c, "") for c in 頭] for r in g[1:]]
    return [頭, *行たち]


def _前の版の名(kw: dict) -> dict:
    """月次へ渡った 出口 の頭の名（今ある名・履歴にある名）だけ（取り込み・支給控除一覧 は 名を付ける の外）。"""
    return {k: v for k, v in (kw.get("出口") or {}).items() if k in ("今ある名", "履歴にある名")}


def _台帳の持ち主のタブ() -> list[str]:
    """年の台帳の役のうち Drive のタブを持つ役（型の「同じタブ」で他の役のタブに同居する役は除く）。"""
    from 月次 import 年の台帳を起こす as 年
    台帳 = 型の口.名("台帳")
    return [t for t in 年.台帳のタブ if not 型の口.タブ(台帳, t).get("同じタブ")]


def _main(monkeypatch, tmp_path, d, 根, 受け):
    import drive口
    monkeypatch.setattr(drive口, "開く", lambda **_: d)
    回す = 元.回す口()

    def 読んで回す(口, 置き場, 会社, 支給月, 回):
        受け.update(置き場)
        return 回す(口, 置き場, 会社, 支給月, 回)
    monkeypatch.setattr(出す, "読んで回す", 読んで回す)
    return 出す.main(["--会社", 手.会社, "--支給月", "2099-01", "--回", "給与", "--根", 根])


def test_置き場の表から1命令で読む_回す_書く(monkeypatch, tmp_path, capsys):
    d, 根, ids = _事務所()
    受け = {}
    code = _main(monkeypatch, tmp_path, d, 根, 受け)
    out = json.loads(capsys.readouterr().out)
    assert code == 0 and out["出した"] is True, out
    名と版 = 元.名と版
    出す物 = ids[f"2099.01支給（12月分）/{名と版.出す置き場}"]
    本たち = {型の口.タブの本(型の口.名("マスタ"), t) for t in 型の口.マスタのタブたち()}
    assert 本たち == {型の口.Driveの名("マスタ"), 型の口.タブの本(型の口.名("マスタ"), "変更の記録")}
    assert {k: 受け.get(k) for k in (*本たち, "台帳", "事務所", "給与のルール", "作業のルール", "質問と回答", "事務所のルール",
                                    名と版.出す置き場, 名と版.履歴の置き場, "管理表", "顧客ID")} == {
        **{b: ids[b] for b in 本たち}, "顧客ID": 顧客.自社,
        "台帳": ids[2099], "事務所": ids["管理表"], "給与のルール": ids["給与のルール"],
        "作業のルール": ids["作業のルール"], "質問と回答": ids["質問と回答"],
        "事務所のルール": ids["事務所のルール"], 名と版.出す置き場: 出す物,
        名と版.履歴の置き場: ids["履歴"], "管理表": ids["管理表"]}
    assert d.名で引く(出す物, out["置いた"][0]["名"]) is not None   # 月の 2_出す物 へ書いた


@pytest.mark.parametrize("月のフォルダ", [(), ("2099.01支給（12月分）", "2099.01支給（1月分）")])
def test_月のフォルダが1つに決まらなければ何も作らず止める(monkeypatch, tmp_path, capsys, 月のフォルダ):
    d, 根, _ = _事務所(月のフォルダ)
    前 = {k: (v["name"], v["親"]) for k, v in d.物.items()}
    code = _main(monkeypatch, tmp_path, d, 根, {})
    out = json.loads(capsys.readouterr().out)
    assert code == 2 and out["出した"] is False
    if 月のフォルダ:
        assert any(f"{len(月のフォルダ)} つ" in r for r in out["赤"]), out
    else:   # 月のフォルダが無い＝勤怠が来ていない。隠れた訳（名が読めない・外に置いた・共有が切れた）も言う
        assert any("この月の勤怠が来ていない（2099-01 の月のフォルダが無い）" in r and "隠れた訳" in r for r in out["赤"]), out
    assert {k: (v["name"], v["親"]) for k, v in d.物.items()} == 前


def test_型39の木から計算の元を全部読む(monkeypatch, capsys):
    """本物の 出す置き場へ・読んで回す を通し、月次へ渡る計算の元（マスタの全タブ・管理表の既定・年の台帳の全タブ・
    前の年の台帳・1_決まり の給与のルール／作業のルール・事務所の根の 質問と回答）が全部、型 41 の Drive の名で読めて渡る事を確かめる。
    月次の計算は作り物（受けた物を控えるだけ）。値は全部作り物。"""
    import drive口
    import 月次
    from 月次 import 年の台帳を起こす as 年
    d, 根, ids = _事務所(前の年=True)
    monkeypatch.setattr(drive口, "開く", lambda **_: d)
    受け = {}

    def 月を回す(支給月, 会社, タブ, **kw):
        受け.update(タブ=タブ, kw=kw)
        名 = 元.名と版.名を付ける("取り込み", 会社, 元.名と版.出す支給月(支給月, "月"), **_前の版の名(kw))
        x = 元.SimpleNamespace(物="取り込み", 名=名, 表=元.copy.deepcopy(手.表), 渡し方="表", csvの中身=lambda: b"",
                               人=tuple(r[0] for r in 手.表[1:]))
        return {"取り込み": x, "支給控除一覧": [], "外した人": [], "仮の人の行": [], "待つ訳": [], "除いた人": [],
                "有給休暇管理表": 元.有給の作り物(x, 会社, 支給月, _前の版の名(kw))}

    def 前の年(支給年, 前, *, 社員=None):
        受け["前の年"] = 前
        return {"前の確定した勤怠": [], "前の確定した勤怠の区間": [], "前の締めの記録": []}
    monkeypatch.setattr(月次, "月を回す", 月を回す)
    monkeypatch.setattr(年, "前の年の確定した勤怠", 前の年)
    code = 出す.main(["--会社", 手.会社, "--支給月", "2099-01", "--回", "給与", "--根", 根, "--試しに書かない"])
    out = json.loads(capsys.readouterr().out)
    assert code == 0 and not out.get("赤"), out
    タブ, kw = 受け["タブ"], 受け["kw"]
    マ = 型の口.名("マスタ")
    for t in 型の口.マスタのタブたち():   # マスタは全タブ・自社の行だけ（作り物の他社は落ちる）
        assert len(タブ[t]) == 1 and タブ[t][0]["会社"] == 手.会社, (t, タブ[t])
        assert set(タブ[t][0]) == set(型の口.見出し(マ, t)), t   # Drive の列（顧客ID・社員ID）は道具の内の列へ戻る
    assert タブ["事務所"] == [既定の頭, 版の行(), 写しの行()]   # 既定は見出しと Drive の版・写しの印の行だけ（どちらも会社の決まりでない）
    台帳 = 型の口.名("台帳")
    持ち主 = _台帳の持ち主のタブ()
    渡った = {**{t: v for t, v in タブ.items() if t in 年.台帳のタブ}, **{t: v for t, v in kw.items() if t in 年.台帳のタブ}}
    for t in 持ち主:
        if t == 月次.賞与の元.鍵:
            continue
        assert 渡った[t] == [list(型の口.見出し(台帳, t))], t
    # 前の年の台帳の 月の数字の口 は読まない（型 47 までに起こした前の年の台帳にタブが無くても止めない・前の年の月の数字は要らない）
    # 前の年の 平均賃金の元 は別に読んで 前の平均賃金の元 で渡す（タブが無い前の年の台帳でも会社ごと止めない）
    assert set(受け["前の年"]) >= set(持ち主) - {"月の数字の口", "平均賃金の元"}
    assert not {"月の数字の口", "平均賃金の元"} & set(受け["前の年"])
    assert kw["前の平均賃金の元"] == [list(型の口.見出し(台帳, "平均賃金の元"))] and kw["平均賃金の元が無い"] is False
    assert kw["給与のルール"] == "作り物" and kw["作業のルール"] == "作り物"
    # 出口: 前の版の名＋取り込み（道具＝形の名・形＝事務所のルール.md の共通の形）＋支給控除一覧（時間の書き方は月次が読む）
    assert kw["出口"] == {**_前の版の名(kw), "支給控除一覧": {}, "取り込み": {"道具": "作り物の給与ソフト", "形": {
        "名": "作り物の給与ソフト", "鍵の欄": "作り物の番号", "文字コード": "utf-8", "渡し方": "表", "委託も取り込む": "いいえ"}}}
    assert set(_前の版の名(kw)) == {"今ある名", "履歴にある名"}
    assert list(kw["質問と回答"].問いたち) == [] and kw["顧客ID"] == 顧客.自社
    assert kw["出し済みの月たち"] == []
    同居 = [t for t in 年.台帳のタブ if 型の口.タブ(台帳, t).get("同じタブ")]
    assert 同居, "型に同居の役が無い＝この見張りを畳む"
    for t in 同居:   # 型の「同じタブ」の役は、同居のタブ（持ち主の列＋その役の列）からその役の列だけを列の名で抜いて渡る
        assert 渡った[t] == [list(型の口.見出し(台帳, t))], (t, 渡った.get(t))


def _回して読む(monkeypatch, capsys, 会社の字):
    """--会社 に 会社の字 を渡して 1 命令で出し、(月を回す が受けた会社, stdout, 出た取り込み, 管理表の月の表) を返す。
    月を回す は作り物だが、月次と同じく 会社 の列で行を絞る（渡った字が行の 会社 と合わなければ人が 0 人になる）。"""
    import drive口
    import 月次
    from 月次 import 年の台帳を起こす as 年
    d, 根, ids = _事務所()
    monkeypatch.setattr(drive口, "開く", lambda **_: d)
    受け = {}

    def 月を回す(支給月, 会社, タブ, **kw):
        受け["会社"] = 会社
        人 = [r["NO"] for r in タブ["社員"] if r["会社"] == 会社]   # 月次と同じ絞り（行の 会社 は会社の一覧の呼び名）
        名 = 元.名と版.名を付ける("取り込み", 会社, 元.名と版.出す支給月(支給月, "月"), **_前の版の名(kw))
        表 = [手.表[0]] + [r for r in 手.表[1:] if r[0] in 人]
        x = 元.SimpleNamespace(物="取り込み", 名=名, 表=表, 渡し方="表", csvの中身=lambda: b"", 人=tuple(r[0] for r in 表[1:]))
        return {"取り込み": x, "支給控除一覧": [], "外した人": [], "仮の人の行": [], "待つ訳": [], "除いた人": [],
                "有給休暇管理表": 元.有給の作り物(x, 会社, 支給月, _前の版の名(kw))}
    monkeypatch.setattr(月次, "月を回す", 月を回す)
    monkeypatch.setattr(年, "前の年の確定した勤怠", lambda *a, **k: {"前の確定した勤怠": [], "前の確定した勤怠の区間": [], "前の締めの記録": []})
    code = 出す.main(["--会社", 会社の字, "--支給月", "2099-01", "--回", "給与", "--根", 根])
    out = json.loads(capsys.readouterr().out)
    assert code == 0 and out["出した"] is True, out
    出す物 = ids[f"2099.01支給（12月分）/{元.名と版.出す置き場}"]
    出た = d.表を読む(d.名で引く(出す物, out["置いた"][0]["名"])["id"], "'取り込み'!A1:Z")
    月 = d.表を読む(ids["管理表"], f"'{元.月のタブ}'!A1:Z")
    for p in out["置いた"]:
        p.pop("url", None)
    return 受け["会社"], out, 出た, 月


def test_会社は顧客IDで渡しても呼び名で渡しても同じ人と出力になる(monkeypatch, capsys):
    """--会社 の字は drive口.置き場.会社の置き場 が会社の一覧で 1 度だけ決め、月を回す・管理表の行へ同じ呼び名を渡す。
    前: --会社 の字をそのまま月を回す・管理表へ渡した＝顧客ID で渡すと 会社 の列の絞りが合わず人が 0 人で出た。"""
    a = _回して読む(monkeypatch, capsys, 顧客.自社)
    b = _回して読む(monkeypatch, capsys, 手.会社)
    assert a[0] == b[0] == 手.会社   # 月を回す は呼び名を受ける（顧客ID を受けない）
    assert len(a[2]) > 1 and a[2] == b[2]   # 出す人と出した表が同じ（0 人でない）
    assert a[1] == b[1] and a[1]["顧客ID"] == 顧客.自社 and "会社" not in a[1]   # 出す の返りは顧客ID だけ（会社名を出さない）
    assert a[3] == b[3] and [r[0] for r in a[3][1:]] == [顧客.自社]   # 月の表の行は顧客ID の 1 行（行を足さない）


def test_回が月で事務所の根に質問と回答が無ければ前の置き場を読まず赤で止まる(monkeypatch, capsys):
    """型 41: 質問と回答 は事務所の根の 1 冊。根に無く前の置き場 1_決まり にだけ在る時、出す.py は前の置き場を
    読まずに赤で止まる（止まりを照らせない月を出さない）。月を回す は呼ばれない。値は全部作り物。"""
    import drive口
    import 月次
    d, 根, ids = _事務所(前の置き場の質問と回答=True)
    del d.物[ids["質問と回答"]]   # 事務所の根の 1 冊を除く（前の置き場の本だけが残る）
    monkeypatch.setattr(drive口, "開く", lambda **_: d)
    呼んだ = []
    monkeypatch.setattr(月次, "月を回す", lambda *a, **k: 呼んだ.append(1))
    前 = {k: (v["name"], v["親"]) for k, v in d.物.items()}
    code = 出す.main(["--会社", 手.会社, "--支給月", "2099-01", "--回", "給与", "--根", 根])
    out = json.loads(capsys.readouterr().out)
    assert code != 0 and out["出した"] is False, out
    assert any("質問と回答 が無い" in r for r in out["赤"]), out
    assert not 呼んだ
    assert {k: (v["name"], v["親"]) for k, v in d.物.items()} == 前   # 何も作らない・移さない


@pytest.mark.parametrize("事務所のルール, 訳", [(None, "事務所のルール が無い"),
                                         ("# 作り物\n\n## 1 給与ソフトと取り込みの形\n\n- 鍵の欄: 作り物の番号\n", "名 が無い")])
def test_事務所のルールに給与ソフトの形が無ければ赤で止まる(monkeypatch, capsys, 事務所のルール, 訳):
    """出口（取り込み・支給控除一覧）は事務所のルール.md の給与ソフトの形から組む。md が無い・形の 名 が無い時は
    月を回す を呼ばず赤で止まる（出口を名だけで渡して月次の奥で止まらない）。何も作らない。値は全部作り物。"""
    import drive口
    import 月次
    d, 根, _ = _事務所(事務所のルール=事務所のルール)
    monkeypatch.setattr(drive口, "開く", lambda **_: d)
    呼んだ = []
    monkeypatch.setattr(月次, "月を回す", lambda *a, **k: 呼んだ.append(1))
    前 = {k: (v["name"], v["親"]) for k, v in d.物.items()}
    code = 出す.main(["--会社", 手.会社, "--支給月", "2099-01", "--回", "給与", "--根", 根])
    out = json.loads(capsys.readouterr().out)
    assert code != 0 and out["出した"] is False, out
    assert any(訳 in r for r in out["赤"]), out
    assert not 呼んだ
    assert {k: (v["name"], v["親"]) for k, v in d.物.items()} == 前


@pytest.mark.parametrize("壊す", ["締めの列が無い", "締めの列が2つ"])
def test_同居のタブで締めの記録の列が読めないと空と読まず止まる(monkeypatch, capsys, 壊す):
    """締めの記録 は 6_計算の結果（人ごと）に 人ごとの月の数字 と同居する（型の「同じタブ」）。その列が無い・同じ名が 2 つある時は
    締めの記録を空（＝誰も締まっていない記録）と読まず、赤で止め、月を回す を呼ばない。
    前: 見出しが合わない同居の役は渡さず知らせだけ出し、月を回す は締めの記録を None＝空として回した。値は全部作り物。"""
    import drive口
    import 月次
    d, 根, ids = _事務所()
    台帳 = 型の口.名("台帳")
    名 = 型の口.タブの名(台帳, "人ごとの月の数字")
    g = d.物[ids[2099]]["タブ"][名]
    if 壊す == "締めの列が無い":
        g[0] = [c for c in g[0] if c != "締めの状態"]
    else:
        g[0] = [*g[0], "締めの状態"]
    monkeypatch.setattr(drive口, "開く", lambda **_: d)
    呼んだ = []
    monkeypatch.setattr(月次, "月を回す", lambda *a, **k: 呼んだ.append(1))
    code = 出す.main(["--会社", 手.会社, "--支給月", "2099-01", "--回", "給与", "--根", 根, "--試しに書かない"])
    out = json.loads(capsys.readouterr().out)
    assert code != 0 and out["出した"] is False and not 呼んだ, out
    assert any("締めの記録 の行" in x and "空と読まない" in x for x in out["赤"]), out


def test_止める訳にDriveのidを出さない(monkeypatch, tmp_path, capsys):
    """Drive の口の赤（API の文に id が混ざる）も、出す の JSON の 赤 では <id> に伏せる。短い字・月・問いの鍵は伏せない。
    id は作り物（30 字の英数）。"""
    d, 根, _ = _事務所()
    作り物のid = "1AbCdEfGhIjKlMnOpQrStUvWxYz012"
    monkeypatch.setattr(出す, "読んで回す", lambda *a, **k: ({}, [f"マスタ: 読めない（HttpError: files/{作り物のid} not found）・2099.01支給・Q-作り物-001"]))
    import drive口
    monkeypatch.setattr(drive口, "開く", lambda **_: d)
    code = 出す.main(["--会社", 手.会社, "--支給月", "2099-01", "--回", "給与", "--根", 根])
    字 = capsys.readouterr().out
    out = json.loads(字)
    assert code != 0 and out["出した"] is False, out
    assert 作り物のid not in 字 and 根 not in 字, 字
    assert any("files/<id>" in r and "2099.01支給" in r and "Q-作り物-001" in r for r in out["赤"]), out


def test_止まり_出し直しの候補_形の崩れの文もDriveのidを伏せる(monkeypatch):
    """赤だけでなく 止まり・出し直しの候補・形の崩れ（人に見せる文）も 出す の 1 か所で <id> に伏せる。問いの鍵・月・社員ID は残す。
    id は作り物（30 字の英数）。"""
    作り物のid = "1AbCdEfGhIjKlMnOpQrStUvWxYz012"
    芯の返り = {"出した": False, "赤": [f"作り物 {作り物のid}"],
             "止まり": [{"対象": "0001", "問いの鍵": "Q-作り物-091", "何が": f"files/{作り物のid}", "何をすれば通るか": "作り物"}],
             "出し直しの候補": [{"問いの鍵": "Q-作り物-092", "効く月": "2099-01", "何が": f"作り物 {作り物のid}"}],
             "形の崩れ": [f"問い Q-作り物-093: 作り物 {作り物のid}。通すには 作り物"]}
    monkeypatch.setattr(出す, "_出す", lambda *a, **k: (2, 芯の返り))
    code, out = 出す.出す(None, {}, "2099-01", "給与")
    字 = json.dumps(out, ensure_ascii=False)
    assert code == 2 and 作り物のid not in 字, 字
    assert out["止まり"][0]["何が"] == "files/<id>" and out["止まり"][0]["対象"] == "0001"
    assert out["出し直しの候補"][0]["効く月"] == "2099-01" and "<id>" in out["出し直しの候補"][0]["何が"]
    assert "Q-作り物-093" in out["形の崩れ"][0] and "<id>" in out["形の崩れ"][0]
