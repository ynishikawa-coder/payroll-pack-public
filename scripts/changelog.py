#!/usr/bin/env python3
"""変更の記録の断片（CHANGELOG.d/）を照らす・束ねる・版の節にする。決まりの正本は CHANGELOG.d/README.md。

全部の PR が CHANGELOG.md の「未リリース」の末尾へ 1 行を足すと、1 本入るたびに残りの PR が全部ぶつかり、git の自動の
取り込みが行を出した版の節へ紛れ込ませる事も起きた（#249・#252 の寄せ直し・台帳 2026-11-20）。そこで、PR ごとに
CHANGELOG.d/<YYYYMMDD>-<話題>.txt を 1 つ足し（枝の名と同じ＝2 本の PR が同じ file を作らない）、CHANGELOG.md の
「未リリース」には決まった 1 行だけを置く。版を出す時だけ、断片を束ねて版の節にし断片を消す（`版` の口）。
版の節（`## [vX.Y.Z] - YYYY-MM-DD`）の形と印の打ち方（tag.yml）は今までと同じ。

  python3 scripts/changelog.py check                     # 形を照らす（赤なら 1）
  python3 scripts/changelog.py                           # 未リリースの断片を、main に入った順（新しい物が上）で見せる
  python3 scripts/changelog.py 版 vX.Y.Z YYYY-MM-DD <合図の URL>
                                                         # 断片を束ねて版の節を CHANGELOG.md に作り、断片を消す（版を出す PR）
                                                         # 合図の URL＝出してよいと決めた決定DB の行（下の「出す合図」）。無ければ止める
                                                         # 型の版の番号もここで付ける（下の「型の版の番号」）
  python3 scripts/changelog.py adopt <古い形の CHANGELOG.md|-> <断片の file> [<取り込む先・既定 origin/main>]
      # 古い形で「未リリース」に足した自分の行を断片へ移す（この形の前に枝を切った PR が main を取り込む時）。
      # すでに在る行は取り込む先の版から読む（作業中のぶつかった CHANGELOG.md からは読まない）

型の版の番号（型.json の `版`＝初期設定/型.json・管理表/型.json・有給/型.json、と 道具/寄せ/直し/直し_NNNN.json の番号）: PR では
付けない。型を変える PR は断片の行に、どの型かを名指しして `<型の名>の型の版 次`（例 `初期設定の型の版 次`・`管理表の型の版 次`）と書き
（行の頭は `- 互換が切れる: `）、初期設定の型の直しの記録を置くなら 道具/寄せ/直し/未採番/<断片と同じ名>.json（`版`・`前の版` の鍵を
持たない）に置く。版を出す PR の `版` の口が、型ごとに、その型の `次` を持つ断片を main に入った順（古い物から）に 1 つずつ数えて番号を
付け、その型.json の `版` を上げ、未採番の記録を 直し_NNNN.json（`版`・`前の版` を書き込む）へ移し、節の `次` を番号に替える。
PR ごとに番号を先に取ると、並んだ PR が同じ番号を取り、入った順で付け直しが要った（2 度、2 本の PR が同じ番号でぶつかった・
原因の台帳）。番号は版を出す PR の 1 か所で、合流の順から決める。

出す合図: 版は、出してよいと決めた記録（決定DB の行・「誰が出すか」の列に出す人 1 人）が在る時だけ出す。合図を
持たずに版を出すと、止めた版が出て取り消せない（v0.58.0 は止める知らせの前に出た・原因の台帳）。`版` の口は合図の行の URL を
要る引数に持ち、無い・形が違えば節を書かずに止め、誰に何を聞くかを言う。渡された URL の行の id（32 桁）を版の節の
見出しの次の行に `出す合図: 決定DB の行 <id>` と書く（見出しの形は変えない＝印を打つ道具が今のまま読む）。URL そのものは
書かない＝CHANGELOG は公開の写しへ出て、公開の検査は Notion の文書の URL を置かせない。v0.58.1 から後の節にこの行が
無ければ骨の自己検査が赤（`合図の無い版の節`。v0.58.0 までの節は合図の決まりの前に出たので見ない）。

終わりの値: 0 緑・済んだ／1 赤・止めた（形が赤・出す物が無い・節が既に在る・ぶつかった印が残る）／
2 道具が働けない（使い方の誤り・取り込む先が読めない・道具そのものが壊れた）。2 は結果ではない（1 と混ぜない）。
"""
from __future__ import annotations

import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DIR_NAME = "CHANGELOG.d"
# 断片の名: <YYYYMMDD>-<話題>.txt。話題は枝の名の日付の後と同じ字（日本語の枝の名もある＝空白と / だけを拒む）。
NAME_RE = re.compile(r"^\d{8}-[^\s/\\]+\.txt$")
# CHANGELOG.md の「未リリース」に置く決まった 1 行（記録の行は書かない）。
UNRELEASED_HEAD = "## 未リリース"
UNRELEASED_TEXT = "記録は 1 PR に 1 つの file で `CHANGELOG.d/` に置く（書き方は `CHANGELOG.d/README.md`。ここには行を足さない）。版を出す時に `python3 scripts/changelog.py 版` が節にする。"
VERSION_HEAD_RE = re.compile(r"^## \[(v\d+\.\d+\.\d+)\] - (\d{4}-\d{2}-\d{2})$")
# 型の版の番号（版を出す PR だけが付ける・上の「型の版の番号」）。
# 型の名 → 型の正本。断片は `<型の名>の型の版 次` と名指しする（名の無い `型の版 次` は赤）。直し_NNNN を持つのは初期設定の型だけ。
型たち = {"初期設定": "初期設定/型.json", "管理表": "管理表/型.json", "有給": "有給/型.json"}
直しの型 = "初期設定"
型の正本 = 型たち[直しの型]
直しの置き場 = "道具/寄せ/直し"
未採番の置き場 = f"{直しの置き場}/未採番"
次の字 = "型の版 次"   # 見つける字（書く形は 次の形 の名指し）
次の名_RE = re.compile("(" + "|".join(型たち) + r")の型の版 次")


def 次の形(名: str = 直しの型) -> str:
    return f"{名}の{次の字}"
互換の印 = "- 互換が切れる: "
直しの鍵 = ("部品", "当たる", "なぜ", "操作")   # 未採番の記録の鍵（`版`・`前の版` は版を出す時に頭へ書く）
直しの名_RE = re.compile(r"^直し_(\d{4})\.json$")


def fragments(root: Path = ROOT) -> list[Path]:
    d = root / DIR_NAME
    return sorted(p for p in d.iterdir() if p.name != "README.md") if d.is_dir() else []


def unreleased_body(text: str) -> str | None:
    """CHANGELOG.md の「未リリース」の節の中身（見出しの次から次の `## ` の前まで・前後の空白を落とす）。節が無ければ None。"""
    m = re.search(rf"^{re.escape(UNRELEASED_HEAD)}[ \t]*\n(.*?)(?=^## |\Z)", text, re.M | re.S)
    return m.group(1).strip() if m else None


def check(root: Path = ROOT) -> list[str]:
    """形の誤りを全部返す（空なら緑）。"""
    errs: list[str] = []
    main = root / "CHANGELOG.md"
    if not main.is_file():
        return ["CHANGELOG.md が無い"]
    body = unreleased_body(main.read_text(encoding="utf-8"))
    if body is None:
        errs.append(f"CHANGELOG.md に `{UNRELEASED_HEAD}` の節が無い")
    elif body != UNRELEASED_TEXT:
        errs.append(f"CHANGELOG.md の「未リリース」は決まった 1 行だけ（記録の行は自分の枝の {DIR_NAME}/<日付>-<話題>.txt に書く。"
                    f"古い形で足した行は `python3 scripts/changelog.py adopt` で移す・{DIR_NAME}/README.md）")
    d = root / DIR_NAME
    if not (d / "README.md").is_file():
        errs.append(f"{DIR_NAME}/README.md が無い")
    for p in fragments(root):
        if p.is_dir() or not NAME_RE.match(p.name):
            errs.append(f"{DIR_NAME}/{p.name}: 名は <YYYYMMDD>-<話題>.txt（枝 claude/<日付>-<話題> と同じ・空白と / は使わない）")
            continue
        lines = [l for l in p.read_text(encoding="utf-8").splitlines() if l.strip()]
        if not lines:
            errs.append(f"{DIR_NAME}/{p.name}: 中身が無い")
        for n, line in enumerate(lines, 1):
            if not re.match(r"^- \S", line):
                errs.append(f"{DIR_NAME}/{p.name}:{n}: 1 項を 1 行で `- ` から書く（続きの行・見出し・空白で始まる行は書かない）")
    errs += 型の版の誤り(root)
    errs += 取り残し(root) or []
    return errs


def 未採番の記録(root: Path = ROOT) -> list[Path]:
    d = root / 未採番の置き場
    return sorted(d.iterdir()) if d.is_dir() else []


def 次を持つ行(p: Path) -> list[str]:
    return [l for l in p.read_text(encoding="utf-8").splitlines() if 次の字 in l]


def 次の型(p: Path) -> list[str]:
    """断片が `次` を名指しした型の名（型たち の並び・1 つの断片で同じ型は 1 つ）。"""
    名たち = {m for l in 次を持つ行(p) for m in 次の名_RE.findall(l)}
    return [名 for 名 in 型たち if 名 in 名たち]


def 型の版の誤り(root: Path = ROOT) -> list[str]:
    """型の版の番号を PR で付けない形の誤り（空なら緑）。`型の版 次` の行は頭に印・どの型か名指し・未採番の記録は同じ名の断片に
    `初期設定の型の版 次` が在る。"""
    errs: list[str] = []
    断片の名 = {p.stem for p in fragments(root) if NAME_RE.match(p.name)}
    for p in fragments(root):
        if not NAME_RE.match(p.name):
            continue
        for line in 次を持つ行(p):
            if not line.startswith(互換の印):
                errs.append(f"{DIR_NAME}/{p.name}: `{次の字}` の行の頭は `{互換の印.strip()}`（型の版の上げは殻の渡す形が変わる）: {line[:40]}")
            if line.count(次の字) != len(次の名_RE.findall(line)):
                errs.append(f"{DIR_NAME}/{p.name}: `{次の字}` はどの型かを名指しする（{'・'.join(f'`{次の形(名)}`' for 名 in 型たち)}）: {line[:40]}")
    for p in 未採番の記録(root):
        rel = f"{未採番の置き場}/{p.name}"
        if p.suffix != ".json" or not NAME_RE.match(p.stem + ".txt"):
            errs.append(f"{rel}: 名は自分の断片と同じ <YYYYMMDD>-<話題>.json")
            continue
        try:
            obj = json.loads(p.read_text(encoding="utf-8"))
        except ValueError as e:
            errs.append(f"{rel}: JSON として読めない: {e}")
            continue
        if not isinstance(obj, dict) or list(obj) != list(直しの鍵):
            errs.append(f"{rel}: 鍵は {'・'.join(直しの鍵)} をこの順で（`版`・`前の版` は書かない＝版を出す PR が番号を付ける）")
        if p.stem not in 断片の名 or 直しの型 not in 次の型(root / DIR_NAME / f"{p.stem}.txt"):
            errs.append(f"{rel}: 同じ名の断片 {DIR_NAME}/{p.stem}.txt に `{次の形()}` の行が無い（初期設定の型の版を上げない直しは記録を置かない）")
    return errs


def 型の版(root: Path = ROOT, 名: str = 直しの型) -> int:
    return json.loads((root / 型たち[名]).read_text(encoding="utf-8"))["版"]


_型の版の行_RE = re.compile(r'^( "版": )(\d+)(,?)$', re.M)


def 型の版を付ける(root: Path, 断片たち: list[Path]) -> dict[str, dict[str, int]]:
    """型ごとに、その型の `次` を持つ断片を古い物から数え、断片の名 → {型の名: 付けた型の版}。その型.json の `版` を上げ、
    初期設定の型は未採番の記録を直し_NNNN.json へ移す。付ける物が無ければ何も書かない（空の dict）。
    書く前に全部の型を照らす（1 つの型が壊れていれば、どの型.json も書かない）。"""
    古い順 = list(reversed(断片たち))   # 断片たち は新しい物が上＝古い物から数える
    付く = {名: [p for p in 古い順 if 名 in 次の型(p)] for 名 in 型たち}
    付く = {名: ps for 名, ps in 付く.items() if ps}
    if not 付く:
        return {}
    前: dict[str, int] = {}
    for 名 in 付く:
        if not (root / 型たち[名]).is_file():
            raise SystemExit(f"断片が `{次の形(名)}` と書いたが {型たち[名]} が無い")
        前[名] = 型の版(root, 名)
        文 = (root / 型たち[名]).read_text(encoding="utf-8")
        if [int(m.group(2)) for m in _型の版の行_RE.finditer(文)] != [前[名]]:
            raise SystemExit(f"{型たち[名]} の頭の `\"版\": {前[名]},` の行が 1 つに読めない（形を直してから版を出す）")
    番号: dict[str, dict[str, int]] = {}
    for 名, ps in 付く.items():
        for i, p in enumerate(ps, 1):
            番号.setdefault(p.stem, {})[名] = 前[名] + i
    直し = root / 直しの置き場
    直しの番号 = {stem: d[直しの型] for stem, d in 番号.items() if 直しの型 in d}
    for n in 直しの番号.values():
        if (直し / f"直し_{n:04d}.json").exists():
            raise SystemExit(f"{直しの置き場}/直し_{n:04d}.json が既に在る（{型の正本} の `版` {前[直しの型]} と直しの番号が食い違う）")
    for 名, n in 直しの番号.items():
        rec = root / 未採番の置き場 / f"{名}.json"
        if rec.is_file():
            obj = {"版": n, "前の版": n - 1, **json.loads(rec.read_text(encoding="utf-8"))}
            (直し / f"直し_{n:04d}.json").write_text(json.dumps(obj, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
            rec.unlink()
    d = root / 未採番の置き場
    if d.is_dir() and not any(d.iterdir()):
        d.rmdir()
    for 名, ps in 付く.items():
        文 = (root / 型たち[名]).read_text(encoding="utf-8")
        (root / 型たち[名]).write_text(_型の版の行_RE.sub(lambda m: f"{m.group(1)}{前[名] + len(ps)}{m.group(3)}", 文, 1), encoding="utf-8")
    return 番号


def 取り残し(root: Path = ROOT, base: str = "origin/main") -> list[str] | None:
    """一番新しい版の節より前に main（base の first-parent の並び）へ入った断片が、節に入らず残っていれば誤りを返す。
    照らせない（git でない・履歴が浅い・base が無い）なら None（照らしたとは言わない＝呼ぶ側が試験で赤か skip にする）。
    main の同じ commit で入った節と断片（履歴を 1 つに畳んだ公開の写し）は並びが分からないので赤にしない。

    版を出す PR は枝を切った時の断片だけを束ねる。その後に main へ入った断片は、合流すると断片のまま残り、版の節に
    入らない（v0.39.0 の版を出す PR のレビュー・原因の台帳）。断片と節の見出しが main へ入った commit を main の並びで比べ、
    節より新しい断片だけを通す（次の版の物）。main にまだ無い物（今の枝で足した物）は一番新しい側に置く＝合流した時の並び。
    並びは今の枝でなく main で取る: 枝の側の並びで見ると、版の枝へ main を取り込んだ時は main の断片が枝の取り込みの
    commit で足された事になり見逃し、ふつうの枝へ版の後の main を取り込んだ時は自分の断片が節より古く見えて誤って赤にする。"""
    if _git(root, "rev-parse", "--is-inside-work-tree").returncode != 0:
        return None
    if _git(root, "rev-parse", "--is-shallow-repository").stdout.strip() != "false":
        return None
    if _git(root, "rev-parse", "--verify", "-q", f"{base}^{{commit}}").returncode != 0:
        return None
    main = root / "CHANGELOG.md"
    m = next((VERSION_HEAD_RE.match(l) for l in main.read_text(encoding="utf-8").splitlines() if VERSION_HEAD_RE.match(l)), None) \
        if main.is_file() else None
    if m is None:
        return []
    並び = {sha: i for i, sha in enumerate(_git(root, "rev-list", "--first-parent", base).stdout.split())}

    def 位置(*args: str) -> int:
        """その変更を main へ入れた commit の位置（0 が一番新しい）。main に無ければ -1（一番新しい側＝合流した時の並び）。"""
        shas = [s for s in _git(root, "log", "--first-parent", "--diff-merges=first-parent", "--format=%H", base, *args).stdout.split()
                if s in 並び]
        return 並び[shas[-1]] if shas else -1

    見出し = m.group(0)
    節 = 位置("-S", 見出し, "--", "CHANGELOG.md") if 見出し in _git(root, "show", f"{base}:CHANGELOG.md").stdout.splitlines() else -1
    errs = []
    for p in fragments(root):
        rel = str(p.relative_to(root))
        断 = 位置("--diff-filter=A", "-1", "--", rel) if _git(root, "cat-file", "-e", f"{base}:{rel}").returncode == 0 else -1
        if 断 > 節 or 断 == 節 == -1:  # main の同じ commit で入った節と断片は並びが分からない（1 つに畳んだ写し）＝赤にしない
            errs.append(f"{DIR_NAME}/{p.name}: 版 {m.group(1)} の節より前に main へ入った断片が、節に入らず残る（版を出す枝を切った後に"
                        f"入った断片。main を取り込み、この断片の行を版の節へ移して断片を消す）")
    return errs


def _git(root: Path, *args: str) -> subprocess.CompletedProcess:
    return subprocess.run(["git", "-C", str(root), "-c", "core.quotepath=off", *args], capture_output=True, text=True)


def ordered(root: Path = ROOT, ref: str = "HEAD") -> list[Path]:
    """断片を main に入った順の新しい物が上で並べる（ref の first-parent でその file が足された commit の時刻。
    まだ commit していない断片は一番上・同じ時は名の逆順）。git が無い・読めない時は名の逆順。"""
    rows = []
    for p in fragments(root):
        r = _git(root, "log", "--first-parent", "--diff-merges=first-parent", "--no-patch", "--diff-filter=A", "--format=%ct",
                 ref, "--", str(p.relative_to(root)))
        ts = r.stdout.split()
        key = int(ts[-1]) if r.returncode == 0 and ts else float("inf")
        rows.append((key, p.name, p))
    rows.sort(key=lambda r: (r[0], r[1]), reverse=True)
    return [p for _, _, p in rows]


def gathered_lines(root: Path = ROOT, ref: str = "HEAD") -> list[str]:
    """未リリースの断片の行の全部（新しい断片が上・断片の中の並びはそのまま）。"""
    out: list[str] = []
    for p in ordered(root, ref):
        out += [l.rstrip() for l in p.read_text(encoding="utf-8").splitlines() if l.strip()]
    return out


def _働けない(訳: str) -> None:
    """使い方の誤り・読めない元＝道具が働けない。終わりの値 2（1 の「赤・止めた」と混ぜない）で抜ける。"""
    print(f"✗ {訳}", file=sys.stderr)
    raise SystemExit(2)


def with_unreleased(text: str, lines: list[str]) -> str:
    """CHANGELOG.md の文の「未リリース」の決まった 1 行を、断片の行に置き替えた文（照らし・版の節を作る元）。"""
    return text.replace(f"{UNRELEASED_HEAD}\n{UNRELEASED_TEXT}\n", f"{UNRELEASED_HEAD}\n" + "".join(l + "\n" for l in lines), 1)


合図の頭 = "出す合図: 決定DB の行 "
合図のURLの形 = re.compile(r"https://(www\.|app\.)?notion\.(so|com)/[^\s]*?([0-9a-f]{32})(\?[^\s]*)?")
合図のidの形 = re.compile(r"[0-9a-f]{32}")   # 節に書くのは行の id だけ（URL は公開の写しに置かない）
合図の要る初めの版 = (0, 58, 1)   # これより前の節は合図の決まりの前に出た（書き足さない＝出した版の節は書き替えない）
合図が無い時の訳 = ("版を出す合図の記録が無い（または URL の形でない）ので版の節を書かずに止めた。"
              "版を出す持ち主（親の窓・オーナー）に「この版を出してよい」と決めた決定DB の行の URL"
              "（「誰が出すか」の列に出す人が 1 人書いてある行）を聞き、"
              "`python3 scripts/changelog.py 版 vX.Y.Z YYYY-MM-DD <その URL>` で回し直す")


def 合図の無い版の節(text: str) -> list[str]:
    """CHANGELOG の文 → 合図の要る版（v0.58.1 から）の節で、見出しの次の行が `出す合図: 決定DB の行 <32 桁の id>` でない物の赤。"""
    赤, 行たち = [], text.splitlines()
    for i, 行 in enumerate(行たち):
        m = re.match(r"## \[v(\d+)\.(\d+)\.(\d+)\]", 行)
        if not m or tuple(int(x) for x in m.groups()) < 合図の要る初めの版:
            continue
        次 = 行たち[i + 1].rstrip() if i + 1 < len(行たち) else ""
        if not (次.startswith(合図の頭) and 合図のidの形.fullmatch(次[len(合図の頭):])):
            赤.append(f"{行.strip()[3:]}: 見出しの次の行に `{合図の頭}<32 桁の id>` が無い（合図の無い版）")
    return 赤


def release(version: str, date: str, 合図: str | None, root: Path = ROOT) -> str:
    """断片を束ねて版の節を「未リリース」の下に作り、断片を消す。作った節の見出しを返す。

    合図＝出してよいと決めた決定DB の行の URL。無い・形が違えば何も書かずに止める（終わりの値 1）。"""
    if not re.fullmatch(r"v\d+\.\d+\.\d+", version) or not re.fullmatch(r"\d{4}-\d{2}-\d{2}", date):
        _働けない("版は vX.Y.Z・日は YYYY-MM-DD")
    合図の印 = 合図のURLの形.fullmatch(合図.strip()) if 合図 else None
    if not 合図の印:
        raise SystemExit(合図が無い時の訳)
    errs = check(root)
    if errs:
        raise SystemExit("形が赤のまま版を作らない:\n" + "\n".join(errs))
    lines = gathered_lines(root)
    if not lines:
        raise SystemExit("未リリースの断片が無い（出す物が無い）")
    main = root / "CHANGELOG.md"
    text = main.read_text(encoding="utf-8")
    head = f"## [{version}] - {date}"
    if head in text or f"## [{version}]" in text:
        raise SystemExit(f"{version} の節は既に在る")
    断片たち = ordered(root)
    番号 = 型の版を付ける(root, 断片たち)
    lines = []
    for p in 断片たち:
        for l in p.read_text(encoding="utf-8").splitlines():
            if l.strip():
                for 名, n in 番号.get(p.stem, {}).items():
                    l = l.replace(次の形(名), f"{名}の型の版 {n}")
                lines.append(l.rstrip())
    old = f"{UNRELEASED_HEAD}\n{UNRELEASED_TEXT}\n"
    new = f"{old}\n{head}\n{合図の頭}{合図の印.group(3)}\n" + "".join(l + "\n" for l in lines)
    main.write_text(text.replace(old, new, 1), encoding="utf-8")
    for p in fragments(root):
        p.unlink()
    return head


def adopt(source_text: str, target: Path, root: Path = ROOT, base: str = "origin/main") -> list[str]:
    """古い形の CHANGELOG.md（source_text）の「未リリース」の行で、取り込む先 base（既定 origin/main）の CHANGELOG.md と
    断片（base の CHANGELOG.d/ と作業中の CHANGELOG.d/）のどこにも無い物を target の頭へ足す。足した行を返す。

    「すでに在る行」は作業中の CHANGELOG.md から読まない: main を取り込んでぶつかった途中の CHANGELOG.md には、ぶつかった印の
    内側に自分の行がまだ残るので、全部を「すでに在る」と見なして 0 行しか移さず、行が黙って消える（#280 のレビュー）。
    base が読めない時と、作業中の断片にぶつかった印が残る時は止める（黙って進まない）。"""
    body = unreleased_body(source_text) or ""
    r = _git(root, "show", f"{base}:CHANGELOG.md")
    if r.returncode != 0:
        _働けない(f"取り込む先 {base} の CHANGELOG.md を読めない（git fetch origin main をしてから回す・別の先は 3 つ目の引数）: "
                f"{r.stderr.strip()[:200]}")
    have = set(r.stdout.splitlines())
    names = _git(root, "ls-tree", "--name-only", f"{base}:{DIR_NAME}")
    for name in names.stdout.splitlines() if names.returncode == 0 else []:
        if name != "README.md":
            have.update(l.rstrip() for l in _git(root, "show", f"{base}:{DIR_NAME}/{name}").stdout.splitlines())
    for p in fragments(root):
        text = p.read_text(encoding="utf-8")
        if re.search(r"^(<{7}|={7}|>{7})( |$)", text, re.M):
            raise SystemExit(f"{DIR_NAME}/{p.name} にぶつかった印が残る（先にぶつかりを解く）")
        have.update(l.rstrip() for l in text.splitlines())
    new = [l.rstrip() for l in body.splitlines() if l.startswith("- ") and l.rstrip() not in have]
    if new:
        old = target.read_text(encoding="utf-8") if target.exists() else ""
        target.write_text("\n".join(new) + "\n" + old, encoding="utf-8")
    return new


USAGE = "使い方: changelog.py ／ changelog.py check ／ changelog.py 版 vX.Y.Z YYYY-MM-DD <合図の URL> ／ changelog.py adopt <古い形の CHANGELOG.md|-> <断片の file> [<取り込む先・既定 origin/main>]"


def main(argv: list[str]) -> int:
    a = argv[1:]
    if a == []:
        for line in gathered_lines():
            print(line)
        return 0
    if a == ["check"]:
        errs = check()
        for e in errs:
            print(e)
        print("changelog: 赤" if errs else "changelog: 緑")
        return 1 if errs else 0
    if len(a) in (3, 4) and a[0] == "版":   # 合図の URL が無い 3 つの形も受けて、誰に何を聞くかを言って止める
        print(f"changelog: {release(a[1], a[2], a[3] if len(a) == 4 else None)} を作り、断片を消した")
        # 版の口は CHANGELOG の外（型.json の `版`・直し_NNNN.json）も書く。名を選んで commit すると型の版を落とす（v0.58.3・原因の台帳）
        print("changelog: 版の PR には次の全部を入れる（`git add -A`・名を選んで足さない）:")
        print(subprocess.run(["git", "-C", str(ROOT), "-c", "core.quotepath=off", "status", "--short", "--untracked-files=all"],
                             capture_output=True, text=True).stdout.rstrip())
        return 0
    if len(a) in (3, 4) and a[0] == "adopt":
        src = sys.stdin.read() if a[1] == "-" else Path(a[1]).read_text(encoding="utf-8")
        moved = adopt(src, Path(a[2]), base=a[3] if len(a) == 4 else "origin/main")
        print(f"changelog: {len(moved)} 行を {a[2]} へ移した")
        for line in moved:
            print(f"  {line[:80]}")
        return 0
    print(USAGE, file=sys.stderr)  # 知らない口は既定で止める（一覧へ落として緑で返さない）
    return 2


if __name__ == "__main__":
    try:
        sys.exit(main(sys.argv))
    except Exception as e:  # 道具そのものが壊れた＝終わりの値 2（1 の「見つかった・赤」と混ぜない）
        import traceback
        traceback.print_exc()
        print(f"✗ 道具が壊れた（版の記録の道具 changelog.py・終わりの値 2＝結果ではない）: {type(e).__name__}: {e}", file=sys.stderr)
        sys.exit(2)
