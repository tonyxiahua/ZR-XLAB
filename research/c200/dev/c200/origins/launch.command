#!/bin/zsh -f
# The default is the public prepared-file route. A different archive format
# must be selected explicitly. Never combine sets or retry a failed startup.
set -eu
here="${0:A:h}"
if [[ "${here:t}" == outputs ]]; then
  repo="${here:h}/work/zr.nosync/ZR-XLAB"
elif [[ "${here:t}" == origins && "${here:h:t}" == c200 ]]; then
  repo="${here:h:h:h}"
else
  print -u2 '请保留原工作区和项目布局。'
  exit 2
fi
python="$repo/.venv/bin/python"
if [[ ! -x "$python" || ! -f "$repo/dev/c200/d25/run.py" ]]; then
  print -u2 '请保留本机 ZR-XLAB 工作区、Python 环境和同级模拟器。'
  exit 2
fi
case "${1:-}" in
  --verify|--audit|--public)
    [[ $# == 1 ]] || { print -u2 '资料复核不接收模拟器参数。'; exit 2; }
    if [[ "$1" == --verify ]]; then
      exec "$python" -I -B "$repo/dev/c200/origins/verify.py" "$repo/build/checks/zr-origins/evidence"
    fi
    if [[ "$1" == --public ]]; then
      exec "$python" -I -B "$repo/dev/c200/origins/public.py"
    fi
    exec "$python" -I -B "$repo/dev/c200/origins/audit.py"
    ;;
  -h|--help)
    print '默认使用 zr-gui 已准备的机身文件，检查设定列表相邻两行。'
    print '用 --old 或 --default09 作第一个选项，分别指定旧八项或缺少 09 的七项旧档。'
    print '可附加 --main 文件、--folder 目录、--json、--no-view、--stock-orientation。'
    print '单独使用 --audit 核对本机缓存，--public 从 GitHub 重新取公开源码，--verify 离线复核本次七份匿名记录。'
    exit 0
    ;;
  --old) source_args=(); shift ;;
  --default09) source_args=(--default09); shift ;;
  *) source_args=(--prepared) ;;
esac
exec "$python" -I -B "$repo/dev/c200/d25/run.py" --tx-first --menu-check "${source_args[@]}" "$@"
