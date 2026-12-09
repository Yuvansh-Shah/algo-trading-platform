#!/bin/bash
# One-time setup for the spare Mac. Run from any folder:  bash setup.sh
# Needs no sudo, no Xcode tools and no GitHub login. Installs uv (user-level Python manager), downloads the
# public repo, builds a Python 3.12 environment and loads two launchd agents for the PRIVATE desk:
#   com.algodesk.private  every 5 min; trades only on weekdays 09:00-15:59 IST (Telegram bots + analyst executor)
#   com.algodesk.analyst  every 5 min; runs the Claude analyst once in the 08:50 and 14:45 IST slots
# Everything private stays in ~/algo-trading-platform/private; nothing is pushed or published.
set -euo pipefail
DIR="${ALGO_DIR:-$HOME/algo-trading-platform}"
export PATH="$HOME/.local/bin:/opt/homebrew/bin:/usr/local/bin:/usr/bin:/bin:/usr/sbin:/sbin"

if ! command -v uv >/dev/null; then
  echo "Installing uv"
  curl -LsSf https://astral.sh/uv/install.sh | env UV_NO_MODIFY_PATH=1 sh
fi

mkdir -p "$DIR"
if [ ! -f "$DIR/engine/run.py" ]; then
  echo "Downloading the repo"
  tmp=$(mktemp -d)
  curl -fsSL https://codeload.github.com/Yuvansh-Shah/algo-trading-platform/tar.gz/refs/heads/main | tar -xz -C "$tmp"
  rsync -a "$tmp"/algo-trading-platform-main/ "$DIR"/
  rm -rf "$tmp"
fi
cd "$DIR"
uv venv -q --python 3.12 .venv 2>/dev/null || true
uv pip install -q --python .venv/bin/python -r requirements.txt
[ -f config.private.yaml ] || cp config.private.example.yaml config.private.yaml
mkdir -p private/logs analyst/runs

AG="$HOME/Library/LaunchAgents"
mkdir -p "$AG"
for job in private analyst; do
  label="com.algodesk.$job"
  cat > "$AG/$label.plist" <<PLIST
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0"><dict>
  <key>Label</key><string>$label</string>
  <key>ProgramArguments</key><array><string>/bin/bash</string><string>$DIR/scripts/spare-mac/run_$job.sh</string></array>
  <key>StartInterval</key><integer>300</integer>
  <key>RunAtLoad</key><true/>
  <key>StandardOutPath</key><string>$DIR/private/logs/launchd-$job.txt</string>
  <key>StandardErrorPath</key><string>$DIR/private/logs/launchd-$job.txt</string>
</dict></plist>
PLIST
  launchctl bootout "gui/$(id -u)/$label" 2>/dev/null || true
  launchctl bootstrap "gui/$(id -u)" "$AG/$label.plist"
  echo "Loaded $label"
done

echo
echo "Left for you:"
command -v claude >/dev/null || echo "  - Install Claude Code: curl -fsSL https://claude.ai/install.sh | bash"
echo "  - If claude was never signed in here: run  claude  once, sign in, then /exit"
echo "  - Keep the Mac awake on market days (it must not sleep between 08:45 and 16:00 IST)"
echo "Logs: $DIR/private/logs/ and $DIR/analyst/runs/"
