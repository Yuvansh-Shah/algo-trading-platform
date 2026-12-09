# Shared by run_private.sh and run_analyst.sh (sourced, not run).
export PATH="$HOME/.local/bin:/opt/homebrew/bin:/usr/local/bin:/usr/bin:/bin:/usr/sbin:/sbin"
export OPENBLAS_NUM_THREADS=1
export ENGINE_PRIVATE=1
[ -n "${BASH_VERSION:-}" ] || { echo "common.sh must run under bash" >&2; exit 1; }
REPO="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
# Hard guard: only ever operate inside the algo-trading-platform checkout
case "$REPO" in */algo-trading-platform) ;; *) echo "refusing: unexpected repo path $REPO" >&2; exit 1;; esac
[ -f "$REPO/engine/run.py" ] || { echo "refusing: $REPO is not the repo" >&2; exit 1; }
cd "$REPO"
PY="$REPO/.venv/bin/python"
export PATH="$REPO/.venv/bin:$PATH"  # so `python` in the analyst prompt is the venv
mkdir -p private/logs analyst/runs

ist() { TZ=Asia/Kolkata date "+$1"; }
is_weekday() { [ "$(ist %u)" -le 5 ]; }
ist_minutes() { echo $((10#$(ist %H) * 60 + 10#$(ist %M))); }

# Refresh code from the public repo (no git needed). Private files are never touched.
update_code() {
  local max_age_min="${1:-60}" stamp="private/.last_update"
  if [ -f "$stamp" ] && [ -z "$(find "$stamp" -mmin +"$max_age_min" 2>/dev/null)" ]; then return 0; fi
  local tmp; tmp=$(mktemp -d)
  if curl -fsSL --max-time 120 https://codeload.github.com/Yuvansh-Shah/algo-trading-platform/tar.gz/refs/heads/main | tar -xz -C "$tmp"; then
    [ -f "$tmp/algo-trading-platform-main/engine/run.py" ] || { echo "bad download"; rm -rf "$tmp"; return 1; }
    rsync -a \
      --exclude /private/ --exclude /data/ --exclude /.venv/ --exclude /config.private.yaml \
      --exclude /analyst/runs/ --exclude /analyst/decisions/ --exclude /analyst/snapshot.md \
      --exclude /analyst/current_run.json --exclude /.tv_cache/ \
      "$tmp"/algo-trading-platform-main/ "$REPO"/
    if ! cmp -s requirements.txt private/.requirements 2>/dev/null; then
      uv pip install -q --python "$PY" -r requirements.txt && cp requirements.txt private/.requirements
    fi
    touch "$stamp"
    echo "$(date '+%H:%M:%S') code updated"
  else
    echo "$(date '+%H:%M:%S') code update failed, using the copy on disk"
  fi
  rm -rf "$tmp"
}
