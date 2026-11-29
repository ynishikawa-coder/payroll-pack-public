"""回帰の見張り: 顧客ID の字は tests/作り物の顧客ID.py の 1 か所にだけ在る（ほかは名で引く）。

原因の台帳「試験と事故の印に書く ID を、作り物の ID だけを出す口から取らず手で書くので、実の顧客ID が入る道が開いている」の直し。
見るのは字の値（実か作り物か）でなく置き場所＝作り物の字でも、口の外に手で書けば落ちる。口の名に無い ID は引けないので、
試験と印に入る顧客ID は口の作り物だけになる。
CHANGELOG.md は版の束ねが CHANGELOG.d の断片から組む写し（断片はここで見る）なので見ない。
"""
import re
from pathlib import Path

import 作り物の顧客ID as 顧客

根 = Path(__file__).resolve().parents[1]
口 = Path(顧客.__file__).resolve()
形 = re.compile(r"(?<![0-9A-Za-z])C[0-9]{4}(?![0-9])")   # 顧客ID の形（法令番号の …AC0000… は前に英字が在るので当たらない）
見る字 = {".py", ".md", ".txt", ".json", ".yml", ".yaml", ".sh", ".toml"}
見ない = {根 / "CHANGELOG.md"}


def _当たり(根: Path) -> list[str]:
    出 = []
    for p in sorted(根.rglob("*")):
        if not p.is_file() or p.suffix not in 見る字 or p in 見ない or p.resolve() == 口:
            continue
        if any(x.startswith(".") and x not in (".github", ".claude") or x == "__pycache__" for x in p.relative_to(根).parts):
            continue
        for n, 行 in enumerate(p.read_text(encoding="utf-8", errors="replace").splitlines(), 1):
            for m in 形.finditer(行):
                出.append(f"{p.relative_to(根)}:{n}: {m.group()}")
    return 出


def test_顧客IDの字は作り物の口の外に無い():
    assert _当たり(根) == [], "顧客ID を手で書かず tests/作り物の顧客ID.py の名で引く（文書は名か形で書く）"


def test_口は作り物の名だけを出し_名に無い物は引けない():
    assert set(顧客.字) == {"甲", "乙", "丙", "自社", "他社", "無い"}
    assert len(set(顧客.字.values())) == len(顧客.字)
    try:
        顧客.字["実の会社"]
    except KeyError:
        pass
    else:
        raise AssertionError("名に無い ID が引けた")
    try:
        顧客.字["自社"] = 顧客.他社
    except TypeError:
        pass
    else:
        raise AssertionError("口の字を書き換えられた")


def test_見張りは口の外の手書きの字を挙げる(tmp_path):
    手書き = "C" + "1234"   # この file に字を書かない（書けばこの見張りが自分に当たる）
    (tmp_path / "a.py").write_text(f'x = "{手書き}"\n法 = "322AC0000000049"\n', encoding="utf-8")
    (tmp_path / "b.md").write_text("顧客ID=<作り物の自社>\n", encoding="utf-8")
    assert _当たり(tmp_path) == [f"a.py:1: {手書き}"]
