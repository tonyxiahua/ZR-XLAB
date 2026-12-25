#!/bin/zsh -f
# Standalone, read-only input check by default. Never executes launch.json.
set -eu
umask 077
here="${0:A:h}"
if [[ "${here:t}" == outputs ]]; then
  base="${here:h}/work/zr.nosync"
  root="$base/ZR-C200-Cold/research/c200"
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
cold="$root/evidence-portable"
if [[ ! -d "$cold" ]]; then
  cold="$root/build/checks/zr-main-portable/evidence"
fi
if [[ ! -x "$python" || ! -f "$entry" ]]; then
  print -u2 '请保留本地 Python 3.12 环境和独立复验包。'
  exit 1
fi
if [[ -f "$root/SHA256SUMS" ]]; then
  ( cd "$root" && /usr/bin/shasum -a 256 -c SHA256SUMS > /dev/null )
fi

case "${1:-}" in
  --verify-cold|--cold-test|--public-inputs)
    if (( $# != 1 )); then
      print -u2 '复核和自测不接收相机文件或启动参数。'
      exit 2
    fi
    if [[ "$1" == --verify-cold ]]; then
      exec "$python" -I -B "$source_dir/verify_cold.py" "$cold"
    fi
    if [[ "$1" == --public-inputs ]]; then
      exec "$python" -I -B "$source_dir/verify_cold.py" "$cold" --online
    fi
    log="$(/usr/bin/mktemp /tmp/zr-cold-test.XXXXXXXX)"
    trap '/bin/rm -f -- "$log"' EXIT
    print -u2 '只用自写程序核对三种登记布局及八次输入变化。'
    "$python" -I -B "$source_dir/cold_controls.py" > "$log"
    "$python" -I -B "$source_dir/verify_cold.py" "$cold" --new-test "$log"
    exit 0
    ;;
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
    print -r -- '--verify-cold   离线核对输入资料、冷启动和空屏记录'
    print -r -- '--public-inputs 联网重读六份固定输入说明和清单历史'
    print -r -- '--cold-test     用自写程序重跑同进程验证，不使用相机文件'
    print -r -- '--version       同一进程暂停登记、启动、菜单往返和版本复读'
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
