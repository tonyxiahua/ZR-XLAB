#!/bin/zsh -f
# Cardless historical UI profile. Isolated, no HTTP server or persistent settings.
set -eu
here="${0:A:h}"
if [[ "${here:t}" == outputs ]]; then
  repo="${here:h}/work/zr.nosync/ZR-XLAB"
elif [[ "${here:t}" == d25 && "${here:h:t}" == c200 ]]; then
  repo="${here:h:h:h}"
else
  print -u2 '请从原工作区的 outputs 或项目的 dev/c200/d25 目录启动。'
  exit 2
fi
python="$repo/.venv/bin/python"
app="$repo/dev/c200/d25/run.py"
if [[ ! -x "$python" || ! -f "$app" ]]; then
  print -u2 '请保留本机 ZR-XLAB 工作区、Python 环境和同级模拟器。'
  exit 2
fi
exec "$python" -I -B "$app" "$@"
