#!/bin/bash
# RhythMAX launcher for macOS (and Linux).
# With Python 3 it starts the small local server (scores are written to the scores folder automatically).
# Without it, it simply opens the game in your default browser (Chrome recommended).
cd "$(dirname "$0")" || exit 1
PY=""
for p in python3 /opt/homebrew/bin/python3 /usr/local/bin/python3; do
  found="$(command -v "$p" 2>/dev/null)"
  [ -z "$found" ] && continue
  # macOS ships a /usr/bin/python3 stub that pops up an installer when the developer tools are missing
  if [ "$found" = "/usr/bin/python3" ] && [ "$(uname)" = "Darwin" ] && ! xcode-select -p >/dev/null 2>&1; then
    continue
  fi
  PY="$found"
  break
done
if [ -n "$PY" ]; then
  exec "$PY" server.py
elif [ "$(uname)" = "Darwin" ]; then
  open RhythMAX.html
else
  xdg-open RhythMAX.html >/dev/null 2>&1 &
fi
