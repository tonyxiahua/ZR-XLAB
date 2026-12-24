#!/bin/zsh -f
set -eu
here="${0:A:h}"
if [[ "${here:t}" == outputs ]]; then
  repo="${here:h}/work/zr.nosync/ZR-XLAB"
elif [[ "${here:t}" == five && "${here:h:t}" == c200 ]]; then
  repo="${here:h:h:h}"
else
  print -u2 '请保留原工作区和项目布局。'
  exit 2
fi
python="$repo/.venv/bin/python"
if [[ ! -x "$python" || ! -f "$repo/dev/c200/five/run.py" ]]; then
  print -u2 '请保留本机工作区和 Python 环境。'
  exit 2
fi
exec "$python" -I -B "$repo/dev/c200/five/run.py" "$@"
