#!/usr/bin/env bash
# payroll-pack の検査の入口。CI も手元も同じこれを回す。
# 最後の行が「緑: …」なら通り、「赤: …」なら落ち。落ちた時は手前に「落ちた試験: <名>」を 1 行ずつ出す。
# 部には分けない: 公開の検査を回し、
#   引数なし … 全試験（tests/）を回す。
#   引数あり … その試験だけを回す。
# bash の変数の名は英字（bash は日本語の名を受けない）。
set -u
cd "$(dirname "$0")/.."

# 公開の検査（土台 agent-foundation-public の public-guard/guard.py）を repo の中身の全部に当てる。
# 版の印は .github/workflows/土台の版.json の「土台」（1 か所）。本体は repo の外へ版ごとに取る。
# 顧客の語の照合は版を運ぶ時（鍵を持つ workflow）が受け持つ＝ここでは GITHUB_ACTIONS を外して回す。
af_ref=$(python3 -c 'import json; print(json.load(open(".github/workflows/土台の版.json", encoding="utf-8"))["土台"])') \
  || { echo "赤: 土台の版の印（.github/workflows/土台の版.json）が読めない"; exit 1; }
af_dir="${XDG_CACHE_HOME:-$HOME/.cache}/payroll-pack/agent-foundation-public-$af_ref"
if [ ! -f "$af_dir/public-guard/guard.py" ]; then
  rm -rf "$af_dir"; mkdir -p "$(dirname "$af_dir")"
  git clone -q --depth 1 --branch "$af_ref" https://github.com/ynishikawa-coder/agent-foundation-public "$af_dir" \
    || { echo "赤: 公開の検査の本体（土台 $af_ref）を取れない"; exit 1; }
fi

# 版の印（git の tag vX.Y.Z）が読める clone にする。パックの版の正本は版の印だけ（出口/版の口.py）で、締め・出すは版が読めないと
# 正しく止まる＝印の無い clone（窓の浅い clone・tag を取らない clone）では、試験が中身でなく clone の形で落ちる。CI は checkout の
# fetch-depth: 0 で印を持つ。手元も同じ前提をここで揃える（印が読めなければ取り、それでも読めなければ訳を 1 行出して止める）。
# 版の口の無い repo（入口だけを写した作り物の repo）は版を読まない＝見ない。
if [ -f 出口/版の口.py ] && [ -z "$(python3 -m 出口.版の口 版 2>/dev/null)" ]; then
  if [ "$(git rev-parse --is-shallow-repository 2>/dev/null)" = true ]; then
    git fetch -q --tags --unshallow origin 2>/dev/null || true
  else
    git fetch -q --tags origin 2>/dev/null || true
  fi
  if [ -z "$(python3 -m 出口.版の口 版 2>/dev/null)" ]; then
    echo "赤: パックの版が読めない（git の版の印 vX.Y.Z が無い clone・取りに行けない）＝ git fetch --tags --unshallow origin を回してから回し直す"
    exit 1
  fi
fi

if ! env -u GITHUB_ACTIONS -u GITHUB_EVENT_PATH python3 "$af_dir/public-guard/guard.py" --repo . --files-only; then
  echo "赤: 公開の検査が通らない（上の出力を見る）"
  exit 1
fi
echo "公開の検査（土台 $af_ref・中身の全部）: 当たり 0"

# 変更の記録の断片（CHANGELOG.d/）の形。断片の行は版の印の注釈になり、出した版に届く＝崩れたまま印を打たせない。
python3 scripts/changelog.py check
cl_rc=$?
if [ "$cl_rc" -ne 0 ]; then
  echo "赤: 変更の記録の断片の形が崩れている（終了の値 $cl_rc・上の出力を見る）"
  exit 1
fi

log=$(mktemp "${TMPDIR:-/tmp}/payroll-pack-check_all.XXXXXX")
if [ "$#" -eq 0 ]; then
  set -- tests/
fi
python3 -m pytest -q -rfE --durations=30 "$@" 2>&1 | tee "$log"
rc=${PIPESTATUS[0]}
if [ "$rc" -eq 0 ]; then
  rm -f "$log"
  echo "緑: 全部の検査が通った"
else
  grep -E '^(FAILED|ERROR) ' "$log" | sed -E 's/^(FAILED|ERROR) ([^ ]+).*/落ちた試験: \2/'
  echo "出力の全部: $log"
  echo "赤: pytest が落ちた（終了の値 $rc）"
fi
exit "$rc"
