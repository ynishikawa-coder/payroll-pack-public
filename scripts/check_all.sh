#!/usr/bin/env bash
# payroll-pack の検査の入口。CI も手元も同じこれを回す。
# 最後の行が「緑: …」なら通り、「赤: …」なら落ち。落ちた時は手前に「落ちた試験: <名>」を 1 行ずつ出す。
# 検査は部（形・試験・変異）に分けて並べて回す。部の名と分け方の正本は scripts/試験の分け.py（ここに部も file の名も書かない）。
#   PAYROLL_PART=<部>  … その部だけを回す（CI の部ごとの job）。PR・push の差でその部を回さない時は訳を出して緑で終わる。
#   引数なし（手元）  … 全部の部を並べて回し、落ちた試験をまとめて出す。
#   引数あり          … その試験だけを回す。
# bash の変数の名は英字（bash は日本語の名を受けない）。
set -u
cd "$(dirname "$0")/.."

splitter=scripts/試験の分け.py
part="${PAYROLL_PART:-}"
if [ ! -f "$splitter" ]; then part=""; fi

# 部を回さない時（文書だけの直し・変異の試験が守る物に触れない変更）は、その訳を出して緑で終わる。
if [ -n "$part" ]; then
  why=$(python3 "$splitter" 回すか "$part"); run_rc=$?
  echo "$why"
  if [ "$run_rc" -eq 1 ]; then
    echo "緑: 検査（$part）はこの変更では回さない（訳は上の行）"
    exit 0
  elif [ "$run_rc" -ne 0 ]; then
    echo "赤: 検査（$part）を回すかを決められない"
    exit 1
  fi
fi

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

# 手元で引数なし: 全部の部を並べて回す（部ごとにこの入口を PAYROLL_PART 付きで呼ぶ）。
if [ -z "$part" ] && [ "$#" -eq 0 ] && [ -f "$splitter" ] && [ "${GITHUB_ACTIONS:-}" != true ]; then
  names=$(python3 "$splitter" 部) || { echo "赤: 部の名を読めない"; exit 1; }
  mapfile -t parts <<<"$names"
  dir=$(mktemp -d "${TMPDIR:-/tmp}/payroll-pack-check_all.XXXXXX")
  pids=()
  for i in "${!parts[@]}"; do
    PAYROLL_PART="${parts[$i]}" bash scripts/check_all.sh >"$dir/$i.log" 2>&1 &
    pids+=("$!")
  done
  rc=0
  for i in "${!parts[@]}"; do
    if ! wait "${pids[$i]}"; then rc=1; fi
    echo "検査（${parts[$i]}）: $(tail -n 1 "$dir/$i.log")"
  done
  if [ "$rc" -eq 0 ]; then
    rm -rf "$dir"
    echo "緑: 全部の検査が通った"
  else
    cat "$dir"/*.log | grep -E '^落ちた試験: ' || true
    echo "出力の全部: $dir"
    echo "赤: 落ちた部がある"
  fi
  exit "$rc"
fi

# 公開の検査と型の検査は 形 の部（と部を分けない時）が受け持つ。
if [ -z "$part" ] || [ "$part" = 形 ]; then
  if ! env -u GITHUB_ACTIONS -u GITHUB_EVENT_PATH python3 "$af_dir/public-guard/guard.py" --repo . --files-only; then
    echo "赤: 公開の検査が通らない（上の出力を見る）"
    exit 1
  fi
  echo "公開の検査（土台 $af_ref・中身の全部）: 当たり 0"

  # 型の検査: Drive の形の契約と断片の「- Drive の形が変わる: 」の行が両向きで合わなければ止める（比べる相手と範囲の正本は scripts/型の検査.py の頭の説明・ここに写さない）。
  if ! python3 scripts/型の検査.py; then
    exit 1
  fi
fi

log=$(mktemp "${TMPDIR:-/tmp}/payroll-pack-check_all.XXXXXX")
if [ "$#" -eq 0 ]; then
  if [ -n "$part" ]; then
    files=$(python3 "$splitter" 試験 "$part") || { echo "赤: 検査（$part）の試験を決められない"; exit 1; }
    mapfile -t args <<<"$files"
    set -- "${args[@]}"
  else
    set -- tests/
  fi
fi
python3 -m pytest -q -rfE --durations=30 "$@" 2>&1 | tee "$log"
rc=${PIPESTATUS[0]}
if [ "$rc" -eq 0 ]; then
  rm -f "$log"
  if [ -n "$part" ]; then echo "検査（$part）: 通った"; fi
  echo "緑: 全部の検査が通った"
else
  grep -E '^(FAILED|ERROR) ' "$log" | sed -E 's/^(FAILED|ERROR) ([^ ]+).*/落ちた試験: \2/'
  echo "出力の全部: $log"
  echo "赤: pytest が落ちた（終了の値 $rc）"
fi
exit "$rc"
