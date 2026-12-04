"""同じ repo の成功した PR CI を、同じ木・道具の main CI で使う。

検査は部（scripts/試験の分け.py の 1・2・変異）ごとに分けて回し、証拠も部ごとに残して部ごとに照らす。
結果は Actions の短い artifact にだけ残す。PR の本文や申告は読まない。
取れない・比べられない時は再利用しない（check_all.sh が全件を回す）。
公開前の秘密検査・型と履歴の検査を省く口ではない。
"""
from __future__ import annotations

import hashlib
import importlib.util
import importlib.metadata
import json
import os
import platform
import re
import subprocess
import sys
import tempfile
import time
from pathlib import Path


FORMAT = 1
ARTIFACT = "ci-evidence"
COMMAND = ["python3", "-m", "pytest", "-q", "-rfE"]  # の後に部の試験の file（scripts/試験の分け.py が決める）
PARTS = ("1", "2", "変異")  # 形 は main でも毎回回す＝証拠を使わない
# main の CI が照らす時に合流元の PR の CI がまだ走っていれば、終わるまで待つ（全件は 20〜50 分かかる）。
WAIT_SECONDS = 40 * 60
POLL_SECONDS = 30
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import 口の引数  # noqa: E402  (使い方の誤りは終わりの値 64)

_spec = importlib.util.spec_from_file_location("試験の分け", ROOT / "scripts" / "試験の分け.py")
分け = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(分け)


def command(part: str, root: Path = ROOT) -> list[str]:
    """部の実行の命令。PR と main で同じ木なら同じ file の並び（差で変わる 形 は証拠にしない）。"""
    if part not in PARTS:
        raise ValueError("証拠を残さない部")
    return [*COMMAND, *分け.試験(part, None, root)]


def complete_summary(summary: str) -> bool:
    """未知の書式・未実行・期待失敗を、全件成功の代わりにしない。warning は許す。"""
    if not isinstance(summary, str):
        return False
    m = re.fullmatch(r"(\d+ [a-z]+(?:, \d+ [a-z]+)*) in \d+(?:\.\d+)?s(?: \([0-9:]+\))?", summary.strip(" ="))
    if not m:
        return False
    counts = [(int(n), name) for n, name in re.findall(r"(\d+) ([a-z]+)", m[1])]
    return (sum(name == "passed" and n > 0 for n, name in counts) == 1
            and all(name in {"passed", "warning", "warnings"} for _, name in counts))


def run(*args: str, cwd: Path = ROOT) -> str:
    return subprocess.run(args, cwd=cwd, check=True, capture_output=True, text=True, timeout=30).stdout.strip()


def git(*args: str, cwd: Path = ROOT) -> str:
    return run("git", *args, cwd=cwd)


def clean(root: Path) -> bool:
    return not git("status", "--porcelain", "--untracked-files=normal", cwd=root)


def tool(path: Path) -> dict:
    root = Path(git("rev-parse", "--show-toplevel", cwd=path.parent))
    if not clean(root):
        raise ValueError("検査の道具に未記録の変更がある")
    return {"commit": git("rev-parse", "HEAD", cwd=root),
            "tree": git("rev-parse", "HEAD^{tree}", cwd=root),
            "file": hashlib.sha256(path.read_bytes()).hexdigest()}


def environment(guard: Path) -> dict:
    # pytest の選択を外から狭めた実行は、全件成功の証拠にしない。
    if os.environ.get("PYTEST_ADDOPTS") or os.environ.get("PYTEST_PLUGINS"):
        raise ValueError("pytest の追加設定がある")
    if not all(os.environ.get(k) for k in ("ImageOS", "RUNNER_OS", "RUNNER_ARCH", "QA_HTML_CHECK")):
        raise ValueError("runner または確認ページの道具を識別できない")
    return {
        "python": [platform.python_implementation(), platform.python_version()],
        "packages": sorted([d.metadata["Name"].lower(), d.version] for d in importlib.metadata.distributions()),
        "node": run("node", "--version"),
        # ImageVersion は ubuntu-latest の画像が週ごとに替わるたびに動き、PR と main で揃わない（外れの 3 割）。
        # 結果を左右する Python・Node・pip と試験の道具の版は下で直に照らすので、画像の版は照らさない。
        "runner": {k: os.environ[k] for k in ("ImageOS", "RUNNER_OS", "RUNNER_ARCH")},
        # カーネルの版（platform.release）は runner の同じ画像でも機ごとに違い、PR と main で揃わない。
        # 試験の結果を左右するのは OS の種類と CPU の型で、それは照らす。
        "system": [platform.system(), platform.machine()],
        "settings": {k: os.environ.get(k, "") for k in ("CI", "LANG", "LC_ALL", "TZ", "PYTHONHASHSEED", "PYTHONPATH",
                     "PYTEST_DISABLE_PLUGIN_AUTOLOAD", "PYTHONNOUSERSITE", "PYTHONUTF8", "PYTHONSAFEPATH")},
        "qa_html": tool(Path(os.environ["QA_HTML_CHECK"])),
        "guard": tool(guard),
    }


def snapshot(guard: Path, part: str, root: Path = ROOT) -> dict:
    if os.environ.get("GITHUB_ACTIONS") != "true" or not clean(root):
        raise ValueError("CI の記録済みの木ではない")
    checkout = git("rev-parse", "HEAD", cwd=root)
    if checkout != os.environ.get("GITHUB_SHA"):
        raise ValueError("CI と実際の checkout が違う")
    event = os.environ["GITHUB_EVENT_NAME"]
    if event not in ("pull_request", "push"):
        raise ValueError("PR または main の CI ではない")
    out = {"format": FORMAT, "repository": os.environ["GITHUB_REPOSITORY"],
           "run_id": int(os.environ["GITHUB_RUN_ID"]), "attempt": int(os.environ["GITHUB_RUN_ATTEMPT"]),
           "event": event, "checkout": checkout, "tree": git("rev-parse", "HEAD^{tree}", cwd=root),
           "part": part, "command": command(part, root), "environment": environment(guard), "result": "pending"}
    if event == "pull_request":
        payload = json.loads(Path(os.environ["GITHUB_EVENT_PATH"]).read_text(encoding="utf-8"))
        pr = payload["pull_request"]
        out["pr"] = {"number": payload["number"], "head": pr["head"]["sha"], "base": pr["base"]["sha"],
                     "repository": pr["head"]["repo"]["full_name"], "base_ref": pr["base"]["ref"]}
    return out


def write(path: Path, value: dict) -> None:
    path.write_text(json.dumps(value, ensure_ascii=False, sort_keys=True) + "\n", encoding="utf-8")


class GitHub:
    def __init__(self, repository: str):
        self.repository = repository

    def get(self, path: str):
        return json.loads(run("gh", "api", f"repos/{self.repository}/{path}"))

    def evidence(self, run_id: int, attempt: int, part: str) -> dict:
        with tempfile.TemporaryDirectory(prefix="ci-evidence-") as d:
            run("gh", "run", "download", str(run_id), "--repo", self.repository,
                "--name", f"{ARTIFACT}-{part}-{attempt}", "--dir", d)
            path = Path(d) / "evidence.json"
            if path.stat().st_size > 100_000:
                raise ValueError("検査の証拠の形が違う")
            return json.loads(path.read_text(encoding="utf-8"))


def matches(current: dict, previous: dict, pr: dict, workflow: dict) -> bool:
    """本文の申告でなく、同じ repo の CI 実行と PR に結び付く全件成功だけ。"""
    repo = current["repository"]
    return (
        previous.get("format") == FORMAT and previous.get("result") == "full_success"
        and complete_summary(previous.get("summary", ""))
        and re.fullmatch(r"[0-9a-f]{40}", previous.get("checkout", "")) is not None
        and previous.get("event") == "pull_request"
        and previous.get("repository") == repo
        and previous.get("run_id") == workflow["id"]
        and previous.get("attempt") == workflow["run_attempt"]
        and previous.get("pr", {}).get("number") == pr["number"]
        and previous.get("pr", {}).get("head") == pr["head"]["sha"]
        and previous.get("pr", {}).get("repository") == repo
        and previous.get("pr", {}).get("base_ref") == "main"
        and previous.get("tree") == current["tree"]
        and previous.get("part") == current["part"] in PARTS
        and previous.get("command") == current["command"] == command(current["part"])
        and previous.get("environment") == current["environment"]
    )


def wait_for_pr_ci(api: GitHub, head: str, repo: str) -> None:
    """合流が PR の CI の終わる前だと、main の CI が成功を見つけられず全件を回し直していた。"""
    deadline = time.monotonic() + WAIT_SECONDS
    told = False
    while True:
        runs = api.get(f"actions/workflows/ci.yml/runs?event=pull_request&head_sha={head}&per_page=10")
        if not any(w["status"] != "completed" and w["head_sha"] == head
                   and w["head_repository"]["full_name"] == repo for w in runs["workflow_runs"]):
            return
        if time.monotonic() >= deadline:
            return
        if not told:
            report("全件の検査: 合流元の PR の CI がまだ走っているので、終わるのを待ってから照らす。")
            told = True
        time.sleep(POLL_SECONDS)


def reusable(current: dict, api: GitHub) -> dict | None:
    if current["event"] != "push" or os.environ.get("GITHUB_REF") != "refs/heads/main":
        return None
    repo = current["repository"]
    prs = [p for p in api.get(f"commits/{current['checkout']}/pulls")
           if p.get("merged_at") and p.get("merge_commit_sha") == current["checkout"]
           and p["base"]["ref"] == "main" and p["head"]["repo"]
           and p["head"]["repo"]["full_name"] == repo]
    if len(prs) != 1:
        return None
    pr = prs[0]
    wait_for_pr_ci(api, pr["head"]["sha"], repo)
    runs = api.get(f"actions/workflows/ci.yml/runs?event=pull_request&status=success&head_sha={pr['head']['sha']}&per_page=10")
    for workflow in runs["workflow_runs"]:
        if not (workflow["event"] == "pull_request" and workflow["conclusion"] == "success"
                and workflow["status"] == "completed" and workflow["head_sha"] == pr["head"]["sha"]
                and workflow["path"] == ".github/workflows/ci.yml"
                and workflow["repository"]["full_name"] == repo
                and workflow["head_repository"]["full_name"] == repo):
            continue
        previous = api.evidence(workflow["id"], workflow["run_attempt"], current["part"])
        if not matches(current, previous, pr, workflow):
            continue
        # artifact の申告した checkout も GitHub の commit/tree と照合する。
        commit = api.get(f"git/commits/{previous['checkout']}")
        if commit["tree"]["sha"] != current["tree"]:
            continue
        if previous["checkout"] != pr["head"]["sha"] and pr["head"]["sha"] not in {p["sha"] for p in commit["parents"]}:
            continue
        return {"run_id": workflow["id"], "attempt": workflow["run_attempt"],
                "url": f"https://github.com/{repo}/actions/runs/{workflow['id']}",
                "checkout": previous["checkout"], "summary": previous.get("summary", "")}
    return None


def report(text: str) -> None:
    print(text)
    summary = os.environ.get("GITHUB_STEP_SUMMARY")
    if summary:
        with Path(summary).open("a", encoding="utf-8") as f:
            f.write(text + "\n\n")


def main(argv: list[str] | None = None) -> int:
    p = 口の引数.引数の読み(description=__doc__)
    p.add_argument("action", choices=("prepare", "reuse", "finish"))
    p.add_argument("--file", required=True, type=Path)
    p.add_argument("--guard", type=Path)
    p.add_argument("--log", type=Path)
    p.add_argument("--reused", action="store_true")
    p.add_argument("--part", choices=PARTS)
    a = p.parse_args(argv)
    try:
        if a.action == "prepare":
            a.file.unlink(missing_ok=True)
            value = snapshot(a.guard, a.part)
            write(a.file, value)
            report(f"検査の対象: checkout `{value['checkout']}` / tree `{value['tree']}`。"
                   f"Python {value['environment']['python'][1]} / Node {value['environment']['node']} / "
                   f"QA `{value['environment']['qa_html']['commit']}`。")
        elif a.action == "reuse":
            value = json.loads(a.file.read_text(encoding="utf-8"))
            source = reusable(value, GitHub(value["repository"]))
            if source is None:
                report(f"検査（{value['part']}）: 同じ条件の成功結果が無いので今回実行する。")
                return 1
            value["reused_from"] = source
            write(a.file, value)
            report(f"検査（{value['part']}）: {source['url']} の同じ木・道具での成功を使う。公開・型・履歴の検査は 形 が今回も行う。")
        else:
            value = json.loads(a.file.read_text(encoding="utf-8"))
            after = snapshot(a.guard, value["part"])
            if any(value[k] != after[k] for k in ("checkout", "tree", "part", "command", "environment")):
                raise ValueError("検査中に木または道具が変わった")
            value["result"] = "reused_success" if a.reused else "full_success"
            lines = a.log.read_text(encoding="utf-8").splitlines()
            value["summary"] = next((line.strip() for line in reversed(lines) if line.strip()), "")
            if not a.reused and not complete_summary(value["summary"]):
                a.file.unlink(missing_ok=True)
                report("全件の証拠: 未実行・選択除外・期待失敗、または不明な結果があるので再利用用の記録を残さない。今回の試験の終了結果は変えない。")
                return 1
            write(a.file, value)
            report(f"検査の結果: {value['result']} — {value['summary']}。実行コマンドと依存の版はこの run の artifact。")
        return 0
    except (OSError, ValueError, KeyError, TypeError, AttributeError, subprocess.SubprocessError) as e:
        # 証拠の照合失敗で古い成功を使わない。詳細な API 応答や環境の中身はログに出さない。
        if a.action != "reuse":
            a.file.unlink(missing_ok=True)
        report(f"検査の証拠: {a.action} を完了できない（{type(e).__name__}）。既存の全件成功としては使わない。")
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
