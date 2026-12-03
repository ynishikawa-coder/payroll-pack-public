"""出す.py が確認ページを読まない（選択肢の振り分けの正本は 質問と回答 の 振り分け のタブの候補の行）・月次へ 問いの行たち を
渡さない事、外した人の理由を管理表の行に載せる事の見張り。値は全部作り物。"""
from __future__ import annotations

import json
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import test_出す as 元  # noqa: E402
import test_出す_置き場 as 置  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "月次"))
from 月次_試験の例 import 例の問い, 例の表  # noqa: E402
import 作り物の顧客ID as 顧客  # noqa: E402

手, 出す = 元.手, 元.出す
顧 = 顧客.自社


def _問いを書く(d, 本: str, 表) -> None:
    from 初期設定 import 質問と回答 as 問答
    行たち = [SimpleNamespace(**{k: x.get(k, "") for k in 問答._列["問い"]}) for x in 表.問いたち]
    d.表へ書く(本, f"'{問答.Driveのタブ('問い')}'!A1", [問答.見出し("問い"), *[問答._行の値("問い", x) for x in 行たち]])


def _置いて回す(monkeypatch, capsys, 回: str = "月", *, 前に=None, 緑: bool = True):
    """聞いている問い（答えの無い問い）を置いて出す.main を回す → (月次が受けた kw, 出す の JSON)。
    前に(d, ids) は回す前に置き場へ足す物・緑=False の時は (code, out, d) を返す。"""
    import drive口
    import 月次
    from 月次 import 年の台帳を起こす as 年
    d, 根, ids = 置._事務所()
    _問いを書く(d, ids["質問と回答"], 例の表(問いたち=[{**例の問い("Q-作り物-1", 顧), "リンク": "作り物の無いid"}]))
    monkeypatch.setattr(drive口, "開く", lambda **_: d)
    受け: dict = {}

    def 回した物(支給月, 会社, kw, 物="取り込み", 回の字="月"):
        受け["kw"] = kw
        名 = 元.名と版.名を付ける(物, 会社, 元.名と版.出す支給月(支給月, 回の字), **置._前の版の名(kw))
        x = SimpleNamespace(物=物, 名=名, 表=元.copy.deepcopy(手.表), 渡し方="表", csvの中身=lambda: b"",
                            人=tuple(r[0] for r in 手.表[1:]))
        o = {"取り込み": x, "支給控除一覧": [], "外した人": [], "仮の人の行": [], "待つ訳": [], "除いた人": []}
        if 回の字 == "月":
            o["有給休暇管理表"] = 元.有給の作り物(x, 会社, 支給月, 置._前の版の名(kw))
        return o
    monkeypatch.setattr(月次, "月を回す", lambda 支給月, 会社, タブ, **kw: 回した物(支給月, 会社, kw))
    monkeypatch.setattr(月次, "賞与の元を読む", lambda *a, **k: {"賞与の引数": {}, "支給一覧": [], "支給日": "2099-01-25"})
    monkeypatch.setattr(月次, "賞与を回す", lambda 支給月, 会社, タブ, 支給一覧, **kw: 回した物(支給月, 会社, kw, 回の字="賞与"))
    monkeypatch.setattr(年, "前の年の確定した勤怠", lambda *a, **k: {"前の確定した勤怠": [], "前の確定した勤怠の区間": [],
                                                                "前の締まった勤怠": []})
    if 前に:
        前に(d, ids)
    code = 出す.main(["--会社", 手.会社, "--支給年月", "209901", "--回", 回, "--根", 根])
    out = json.loads(capsys.readouterr().out)
    if not 緑:
        return code, out, d
    assert code == 0 and not out.get("赤"), out
    return 受け["kw"], out


def test_月を回すへ問いの行を渡さず確認ページを読まない(monkeypatch, capsys):
    import 月次
    assert not hasattr(月次, "_確認ページ")
    kw, out = _置いて回す(monkeypatch, capsys, "月")
    assert "問いの行たち" not in kw and kw["質問と回答"] is not None
    assert not any("確認ページ" in x for x in out.get("知らせ", [])), out


def test_賞与を回すへも問いの行を渡さない(monkeypatch, capsys):
    def 賞与の行(d, ids):   # 月の表の賞与の行を起こすのは事務所の ①の道具＝支度で置く
        from 月次 import 月の表 as 月
        本 = ids["管理表"]
        格子 = d.表を読む(本, f"'{元.月のタブ}'!A1:Z")
        行 = dict(zip(元.月の見出し, 元.月の行(回="賞与")))
        行.update(支給年月=月.支給年月("2099-01"), 会社=手.会社)
        d.表へ書く(本, f"'{元.月のタブ}'!A1", [*格子, [行[k] for k in 元.月の見出し]])
    kw, _ = _置いて回す(monkeypatch, capsys, "賞与", 前に=賞与の行)
    assert "問いの行たち" not in kw


def test_外した人の理由は訳ごとに1度だけ_NOを並べる():
    除いた = [{"NO": "0003", "理由": ["作り物の問い Q-作り物-1 の答えが無い"]},
            {"NO": "0004", "理由": ["作り物の問い Q-作り物-1 の答えが無い"]}]
    assert 出す.外した人の節(除いた) == "外した人: 作り物の問い Q-作り物-1 の答えが無い（NO 0003・0004）"


def test_外した人の理由は区切りの字を含んでも節を割らない():
    # 理由の字は「／」「；」を含みうる。「／」は節の区切りなので、そのまま書くと割った時に切れ端が別の節として残る
    節 = 出す.外した人の節([{"NO": "0003", "理由": ["作り物の訳ア・イ", "作り物の訳ウ／エ", "作り物の訳オ；カ"]}])
    assert 出す.止まりの理由を割る(出す.止まりの理由にする([節, "人の書いた作り物の訳"])) == [節, "人の書いた作り物の訳"]


def test_止まった訳が2つでも節は1つ():
    節 = 出す.止まりの節(出す.止まった頭, ["作り物の赤ア", "作り物の赤イ／ウ\n続き"])
    assert 節 == "止まった: 作り物の赤ア；作り物の赤イ/ウ 続き"
    セル = 出す.止まりの理由にする([節, "人の書いた作り物の訳"])
    assert 出す.止まりの理由を割る(セル) == [節, "人の書いた作り物の訳"]


def test_読む途中の上限は別の訳に化けず何も書かずに止める(monkeypatch, capsys):
    import drive口
    d, 根, ids = 置._事務所()
    monkeypatch.setattr(drive口, "開く", lambda **_: d)

    def 上限で読めない(*a, **k):
        raise drive口.上限("作り物の読み")
    monkeypatch.setattr(d, "表を読む", 上限で読めない)
    code = 出す.main(["--会社", 手.会社, "--支給年月", "209901", "--回", "月", "--根", 根])
    out = json.loads(capsys.readouterr().out)
    assert code == 2 and out["出した"] is False, out
    assert any("上限" in r for r in out["赤"]) and not any("計算の元が欠ける" in r for r in out["赤"]), out


def test_管理表の読めない支給月は物を置く前に止める(monkeypatch, capsys):
    """出した物のタブの同じ会社の行の支給年月が読めない字＝新しい版を置く・前の版を移す前に止める（書く途中で止めない）。"""
    import copy
    from 管理表 import 管理表 as 表
    from 月次 import 段の関所 as 関
    monkeypatch.setattr(関, "入る", lambda *a, **k: None)
    monkeypatch.setattr(関, "止める", lambda *a, **k: [])

    def 置いて覚える(d, ids):
        タブ = d.物[ids["管理表"]]["タブ"][表.Driveのタブ("出した物")]
        h = タブ[0]
        タブ.append([{"支給年月": "2099-01", "会社": 手.会社, "顧客ID": 顧客.自社, "組": 元.組, "回": "月"}.get(k, "") for k in h])
        前の物["物"] = copy.deepcopy(d.物)
    前の物 = {}
    code, out, d = _置いて回す(monkeypatch, capsys, 前に=置いて覚える, 緑=False)
    assert code == 2 and out["出した"] is False, out
    assert any("2099-01" in r for r in out["赤"]) and not any("書く途中" in r for r in out["赤"]), out
    def 業務だけ(物):
        写し = {k: copy.deepcopy(v) for k, v in 物.items() if not v["name"].startswith(("月の状態_", "月の根拠_"))}
        for v in 写し.values():
            if v["name"] == 置.型の口.Driveの名("管理表"):
                v.get("タブ", {}).pop(表.Driveのタブ(表.月の表), None)
                v.pop("版", None)   # 月の状態を保存した本全体の版だけは進む
        return 写し
    assert 業務だけ(d.物) == 業務だけ(前の物["物"])   # 不正な既存行も出力も動かさず、失敗の月次記録だけ残す
