"""検査の入口（scripts/check_all.sh）: 落ちた時に、落ちた試験の名が出力の終わりに残る・公開の検査に当たる字は赤。

作り物の試験を tmp に置いて入口に渡す（tests/ の全部は回さない）。
"""
import os
import subprocess
from pathlib import Path

import pytest

根 = Path(__file__).resolve().parents[1]
# 入口の中から入口を呼ばない（入口が引数を読まず tests/ の全部を回す形に戻っても、ここで止まって赤で終わる）
pytestmark = pytest.mark.skipif(os.environ.get("PAYROLL_CHECK_ALL_NESTED") == "1", reason="入口の中の入口")


def _回す(*試験: Path) -> tuple[int, list[str]]:
    p = subprocess.run(["bash", str(根 / "scripts" / "check_all.sh"), *map(str, 試験)], capture_output=True, text=True, timeout=300,
                       env={**os.environ, "PAYROLL_CHECK_ALL_NESTED": "1"})
    return p.returncode, p.stdout.splitlines()


def test_落ちた試験の名と環境が最後の行の手前に出る(tmp_path):
    f = tmp_path / "test_作り物の入口.py"
    # 「…\\n」の直後に「@」を続けて書くと公開の検査がメールの形と読む＝字を分けて置く（check_all.sh の公開の検査の段が見る）
    f.write_text("\n\n\n".join(["import pytest", '@pytest.mark.parametrize("名", ["作り物"])\ndef test_わざと落ちる(名):\n'
                                   '    assert 名 == "違う"', "def test_通る():\n    pass\n"]), encoding="utf-8")
    rc, 行 = _回す(f)
    assert rc == 1
    assert 行[-1].startswith("赤: ")
    名 = [l for l in 行 if l.startswith("落ちた試験: ")]
    assert len(名) == 1 and "test_わざと落ちる" in 名[0], 名
    記録 = next(l for l in 行 if l.startswith("出力の全部: ")).split(": ", 1)[1]
    assert "test_わざと落ちる" in Path(記録).read_text(encoding="utf-8")
    Path(記録).unlink()


def test_通れば最後の行は緑で名も環境も出さない(tmp_path):
    f = tmp_path / "test_作り物の入口.py"
    f.write_text("def test_通る():\n    pass\n", encoding="utf-8")
    rc, 行 = _回す(f)
    assert rc == 0 and 行[-1] == "緑: 全部の検査が通った"
    assert not [l for l in 行 if l.startswith("落ちた試験: ")]


def test_試験の前に止まっても赤(tmp_path):
    f = tmp_path / "test_作り物の入口.py"
    f.write_text("import 作り物の無い部品\n", encoding="utf-8")
    rc, 行 = _回す(f)
    assert rc != 0 and 行[-1].startswith("赤: ")


# ---- 公開の検査の段（土台の public-guard を repo の中身の全部に当てる）----
# 公開の写しへ版を運ぶ時に当たる字（例 メールの形）を、手元と CI の入口で赤にする。作り物の小さな repo を tmp に作り、
# 入口の写しをその中で回す（本物の repo に当たる字を置かない）。当たる字そのものも字を分けて組む（この file が当たらない）。
# 入口の部品は手元の入口が読む物（試験の分け.py は repo の全部に頼る＝写さない。check_all.sh は無ければ部に分けない）。
_入口の部品 = ("scripts/check_all.sh", "scripts/型の検査.py", ".github/workflows/土台の版.json")


def _作り物のrepo(tmp_path: Path, 中身: str) -> Path:
    r = tmp_path / "repo"
    for 名 in _入口の部品:
        (r / 名).parent.mkdir(parents=True, exist_ok=True)
        (r / 名).write_bytes((根 / 名).read_bytes())
    (r / "tests").mkdir()
    (r / "tests" / "test_作り物.py").write_text("def test_通る():\n    pass\n", encoding="utf-8")
    (r / "作り物.md").write_text(中身, encoding="utf-8")
    for a in (["init", "-q"], ["add", "-A"]):
        subprocess.run(["git", *a], cwd=r, check=True, capture_output=True)
    return r


def _入口を回す(r: Path) -> tuple[int, list[str]]:
    # 作り物の repo は CI の出来事（push・PR）の中に無い＝親の CI の環境（GITHUB_*・CI）を渡さず手元として回す。
    env = {k: v for k, v in os.environ.items()
           if k not in ("AF_DENY_BUNDLE", "AF_DENY_WORDS", "AF_DENY_WORDS_FILE", "CI") and not k.startswith("GITHUB_")}
    p = subprocess.run(["bash", str(r / "scripts" / "check_all.sh")], capture_output=True, text=True, timeout=300,
                       cwd=r, env={**env, "PAYROLL_CHECK_ALL_NESTED": "1"})
    return p.returncode, p.stdout.splitlines()


def test_公開の検査に当たらなければ通る(tmp_path):
    rc, 行 = _入口を回す(_作り物のrepo(tmp_path, "作り物の文\n"))
    assert rc == 0 and 行[-1] == "緑: 全部の検査が通った", 行[-6:]
    assert any(l.startswith("公開の検査（土台 v") for l in 行)


@pytest.mark.parametrize("字", [
    "import pytest\\n\\n\\n" + "@pytest.mark.parametrize",   # v0.25 から公開の写しへの運びを止めた形（\n の n がメールの頭に読まれる）
    "連絡は taro" + "@" + "kaisha.co.jp へ",                   # 本物のメールの形
])
def test_公開の検査に当たる字を置くと赤(tmp_path, 字):
    rc, 行 = _入口を回す(_作り物のrepo(tmp_path, 字 + "\n"))
    assert rc == 1 and 行[-1].startswith("赤: 公開の検査が通らない"), 行[-6:]
    assert any("作り物.md: メールアドレス" in l for l in 行)
    assert not any(l.startswith("緑: ") for l in 行)


# ---- 土台の版の印は 1 か所（.github/workflows/土台の版.json）----
# 土台 agent-foundation-public を版の印で固定して読む所（workflow・入口）は印を字で書かず、土台の版.json を直に読む
#（docs/版の出し方.md「読む土台の版の名は … 1 か所にだけ書く」）。土台の版を上げる時にそこだけ替えれば全部がそろう。
_土台の版 = 根 / ".github" / "workflows" / "土台の版.json"
_土台を読む所 = sorted((根 / ".github" / "workflows").glob("*.yml")) + [根 / "scripts" / "check_all.sh"]


def test_土台の版の印は1か所にだけ書く():
    import json
    import re
    版 = json.loads(_土台の版.read_text(encoding="utf-8"))
    印たち = {k: 版[k] for k in ("土台",)}
    for k, v in 印たち.items():
        assert re.fullmatch(r"v\d+\.\d+\.\d+", v), f"土台の版.json の {k} が版の印の形でない: {v}"
    for f in _土台を読む所:
        字 = f.read_text(encoding="utf-8")
        for k, v in 印たち.items():
            assert not re.search(rf"(?<![\d.]){re.escape(v)}(?![\d.])", 字), \
                f"{f.relative_to(根)} が土台の版の印 {v}（{k}）を字で書いている＝土台の版.json を読む"
        # 土台を版の印で取る所（ref: か --branch で印を渡す所）は土台の版.json を読む
        if "agent-foundation-public" in 字 and re.search(r"^\s*ref:|--branch", 字, re.M):
            assert "土台の版.json" in 字, f"{f.relative_to(根)} が土台を版で取るのに 土台の版.json を読まない"
    # 設計の目次（docs/設計/README.md）の 土台の版.json の行も、同じ読む所を挙げる（訳と目次の 2 か所が食い違わない）
    def _読む所の名(字: str) -> set[str]:
        return {Path(n).name for n in re.findall(r"[\w./-]+\.(?:yml|sh)", 字.partition("が直に読む")[0])}
    目次の行 = next((l for l in (根 / "docs" / "設計" / "README.md").read_text(encoding="utf-8").splitlines()
                 if l.startswith("| `.github/workflows/土台の版.json`")), "")
    assert "が直に読む" in 目次の行, "設計の目次に 土台の版.json の行（…が直に読む）が無い"
    assert _読む所の名(目次の行) == _読む所の名(版["訳"].replace("がここを直に読む", "が直に読む")), \
        f"設計の目次と 土台の版.json の訳で読む所が違う: 目次 {sorted(_読む所の名(目次の行))}・訳 {sorted(_読む所の名(版['訳'].replace('がここを直に読む', 'が直に読む')))}"
    # 訳が「ここを直に読む」と挙げる所は実在し本当に読む・見張る試験も実在する（消えた試験・読まなくなった workflow を指したままにしない）。
    # 公開の写しは tag.yml・public-mirror.yml を持っていかない（scripts/public_mirror.py の OMIT）＝元の repo で照らし済み
    if not (根 / "scripts" / "public_mirror.py").is_file():
        return
    読む所, _, 残り = 版["訳"].partition("がここを直に読む")
    assert 残り, "土台の版.json の訳に「…がここを直に読む」が無い"
    for 名 in re.findall(r"[\w./-]+\.(?:yml|sh)", 読む所) + re.findall(r"tests/[\w./-]+\.py", 残り):
        p = next((q for q in (根 / 名, 根 / ".github" / "workflows" / 名) if q.is_file()), None)
        assert p is not None, f"土台の版.json の訳が無い file を指す: {名}"
        if p.suffix in (".yml", ".sh"):
            assert "土台の版.json" in p.read_text(encoding="utf-8"), f"土台の版.json の訳が読むと言う {名} が読んでいない"
