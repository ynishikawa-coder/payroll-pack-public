"""試験の手伝い: 土台の qa-html の check.mjs（確認ページ.py の qa_htmlの道具＝CI は QA_HTML_CHECK・窓は入った docs-kit）を確認ページに当てる 1 か所（tests/確認ページ・tests/初期設定 が読む）。

値の表（config/skill-values.json）に前の答えの命令（docs-kit.qa-html.prior_check_cmd）が在ると、check.mjs は照らした結果の無いページを
赤にする（「前の答えを照らした結果が無い」）。--run-prior でその命令（確認ページ/前の答え.py）を走らせてから照らす。
質問と回答は生成元の問いの会社・確認範囲・期間を持つ作り物の 3 タブ（答え済み 0）。HTML の字から範囲を推測しない。
"""
import importlib.util
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

根 = Path(__file__).resolve().parents[2]
_s = importlib.util.spec_from_file_location("確認ページ_道具の在り処", 根 / "確認ページ" / "確認ページ.py")
_口 = importlib.util.module_from_spec(_s)
_s.loader.exec_module(_口)


def 道具() -> str:
    """土台の check.mjs の path（無ければ ""）。"""
    try:
        return str(_口.qa_htmlの道具())
    except FileNotFoundError:
        return ""


在る = bool(道具() and shutil.which("node"))
無い訳 = "土台の qa-html の check.mjs（CI は QA_HTML_CHECK・窓は入った plugin docs-kit）か node が無い"


def 答えを照らす(答え: dict) -> subprocess.CompletedProcess:
    """答え（qa-html/2）を土台の答えの形の正本（check.mjs --answer）で照らす。"""
    return subprocess.run(["node", 道具(), "--answer", "-", "--json"], input=json.dumps(答え, ensure_ascii=False),
                          capture_output=True, text=True)
if str(根) not in sys.path:
    sys.path.insert(0, str(根))
from 初期設定 import 質問と回答 as _qa  # noqa: E402
def 当てる(f: Path, *足す: str, tmp: Path, 問い: list[dict]) -> subprocess.CompletedProcess:
    """生成元の問いを正規の3タブへ置き、前の答えの照合も実際の読取り口で回す。"""
    格子 = {_qa.Driveのタブ(t): [_qa.見出し(t)] for t in _qa.タブたち}
    for r in 問い:
        範囲 = _qa.確認範囲の字(r["確認範囲"])
        if not 範囲 or not r["会社"]:
            raise ValueError("試験の生成元の問いに会社・確認範囲が必要")
        月ごと = "毎月" if r.get("月ごと") is True else "一度" if r.get("月ごと") is False else str(r.get("月ごと") or "")
        q = _qa.問い(r["問いの鍵"], r["会社"], _qa.月の形(r["支給月"]), r.get("聞いた日", ""), r["質問"], "",
                    仕事=r["仕事"], 月ごと=月ごと, 確認範囲=範囲)
        格子[_qa.Driveのタブ("問い")].append(_qa._行の値("問い", q))
    _qa.読む(格子)
    t = tmp / "質問と回答.json"
    t.write_text(json.dumps(格子, ensure_ascii=False), encoding="utf-8")
    env = {**os.environ, "PAYROLL_QA_ROWS": str(t), "PAYROLL_PACK_DIR": str(tmp / "無いパックの場所")}   # 道具は値の表の repo の根から引く（環境に頼らない）
    env.pop("PAYROLL_QA_COMPANY", None)
    env.pop("PAYROLL_QA_MONTH", None)
    return subprocess.run(["node", 道具(), str(f), *足す, "--run-prior",
                           "--values", str(根 / "config" / "skill-values.json")], capture_output=True, text=True, env=env, cwd=tmp)
