#!/usr/bin/env bash
set -euo pipefail
DIR="$(cd "$(dirname "$0")" && pwd)"
# Move out of the caller's working directory so a repo's mcp.py/mcp/ cannot
# shadow the installed mcp package during the import probe or server startup.
cd "$DIR"

PROBE='import importlib.metadata as m, mcp
v = tuple(int(x) for x in m.version("mcp").split(".")[:2])
assert (1, 10) <= v < (2, 0), v'

for py in \
  "${REVIEW_HELPER_PYTHON:-}" \
  "$HOME/.pyenv/shims/python3" \
  /opt/homebrew/bin/python3 \
  /usr/local/bin/python3 \
  "$(command -v python3 2>/dev/null || true)"; do
  if [[ -n "$py" && -x "$py" ]] && "$py" -c "$PROBE" 2>/dev/null; then
    exec "$py" "$DIR/review_helper_mcp.py" "$@"
  fi
done

for uv_bin in \
  "$HOME/.pyenv/shims/uv" \
  "$HOME/.local/bin/uv" \
  /opt/homebrew/bin/uv \
  "$(command -v uv 2>/dev/null || true)"; do
  if [[ -n "$uv_bin" && -x "$uv_bin" ]]; then
    exec "$uv_bin" run --no-project --with 'mcp>=1.10,<2' python3 "$DIR/review_helper_mcp.py" "$@"
  fi
done

echo "review-helper-mcp: could not find Python with 'mcp>=1.10,<2' installed" >&2
exit 1
