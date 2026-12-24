#!/bin/zsh -f
# Standalone, read-only input check by default. Never executes launch.json.
set -eu
umask 077
here="${0:A:h}"
if [[ "${here:t}" == outputs ]]; then
  base="${here:h}/work/zr.nosync"
  root="$base/ZR-C200-Ready/research/c200"
  python="$base/ZR-XLAB/.venv/bin/python"
elif [[ "${here:t}" == main_source && "${here:h:t}" == c200 ]]; then
  root="${here:h:h:h}"
  python="$root/.venv/bin/python"
  if [[ ! -x "$python" ]]; then
    python=/opt/homebrew/bin/python3.12
  fi
else
  print -u2 '请保留原来的启动器位置。'
  exit 1
fi
entry="$root/dev/c200/five/run.py"
source_dir="$root/dev/c200/main_source"
data="$root/evidence-input"
if [[ ! -d "$data" ]]; then
  data="$root/build/checks/zr-main-input/evidence"
fi
if [[ ! -x "$python" || ! -f "$entry" ]]; then
  print -u2 '请保留本地 Python 3.12 环境和独立复验包。'
  exit 1
fi
if [[ -f "$root/SHA256SUMS" ]]; then
  ( cd "$root" && /usr/bin/shasum -a 256 -c SHA256SUMS > /dev/null )
fi

case "${1:-}" in
  --paired-test|--verify-input)
    if (( $# != 1 )); then
      print -u2 '自测和记录复核不接收相机文件或其他选项。'
      exit 2
    fi
    if [[ "$1" == --verify-input ]]; then
      exec "$python" -I -B "$source_dir/verify_input.py" "$data"
    fi
    log="$(/usr/bin/mktemp /tmp/zr-pair-test.XXXXXXXX)"
    trap '/bin/rm -f -- "$log"' EXIT
    print -u2 '正在运行两组自写计数程序，无相机文件，不测试尼康菜单。'
    "$python" -I -B "$source_dir/paired.py" > "$log"
    "$python" -I -B "$source_dir/verify_input.py" "$data" --new-pair "$log"
    exit 0
    ;;
  --help|-h)
    print '不加参数只预检。单个本地文件或目录也只核对身份。'
    print -r -- '--paired-test   运行自写双文件装载测试'
    print -r -- '--verify-input  离线复核本次实验记录'
    ;;
esac
if (( $# == 1 )) && [[ "$1" != -* ]]; then
  if [[ -d "$1" ]]; then
    set -- --check --main-dir "$1"
  else
    set -- --check --main "$1"
  fi
fi
exec "$python" -I -B "$entry" "$@"
