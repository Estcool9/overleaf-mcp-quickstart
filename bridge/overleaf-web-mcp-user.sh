#!/bin/sh
set -eu
umask 077

# Start with an empty isolated cookie jar when this MCPHub user has not linked
# Overleaf yet. This keeps tools discoverable so the user can run sign_in or
# use the per-user connect portal. A linked user's cookie is injected by MCPHub.
BASE="/dev/shm/overleaf-web-mcp"
mkdir -p "$BASE"
chmod 0700 "$BASE"
# A fresh workspace is created for each per-user MCP runtime. This avoids
# sharing local sync files or browser state, even if two MCPHub users happen
# to authenticate the same Overleaf account.
USER_ROOT="$(mktemp -d "$BASE/session.XXXXXXXX")"
chmod 0700 "$USER_ROOT"
trap 'rm -rf "$USER_ROOT"' EXIT HUP INT TERM
mkdir -p "$USER_ROOT/config/overleaf-web-mcp" "$USER_ROOT/files" "$USER_ROOT/home"
chmod 0700 "$USER_ROOT/config" "$USER_ROOT/config/overleaf-web-mcp" "$USER_ROOT/files" "$USER_ROOT/home"

export OVERLEAF_BASE_URL="https://overleaf.est1.dev"
export OVERLEAF_COOKIE_JAR_FILE="$USER_ROOT/cookies.txt"
export XDG_CONFIG_HOME="$USER_ROOT/config"
export HOME="$USER_ROOT/home"
export OVERLEAF_BROWSER_PATH="/app/data/chromium-overleaf.sh"
export OVERLEAF_LOGIN_TIMEOUT_MS="900000"
export DISPLAY=":99"

# MCPHub isolates the stdio process and encrypted cookie binding by username.
# Local sync files are isolated again at the process level.
export OVERLEAF_LOCAL_READ_ROOTS="$USER_ROOT/files"
export OVERLEAF_LOCAL_WRITE_ROOTS="$USER_ROOT/files"
export OVERLEAF_TOOLSETS="account,projects,files,sync,sections,compile,history"
export OVERLEAF_ALLOWED_EFFECTS="overleaf-read,overleaf-write,overleaf-delete,project-lifecycle,compile,local-read,local-write,sign-in"

if [ -n "${OVERLEAF_COOKIE_HEADER:-}" ]; then
  node /app/data/overleaf-cookie-header-to-jar.mjs "$OVERLEAF_COOKIE_JAR_FILE"
else
  printf "# Netscape HTTP Cookie File\n" > "$OVERLEAF_COOKIE_JAR_FILE"
  chmod 0600 "$OVERLEAF_COOKIE_JAR_FILE"
fi

if ! pgrep -x Xvfb >/dev/null 2>&1; then
  nohup /usr/bin/Xvfb :99 -screen 0 1440x900x24 -nolisten tcp -ac >/app/data/overleaf-web-config/xvfb.log 2>&1 </dev/null &
fi

node /app/data/overleaf-web-mcp/node_modules/overleaf-web-mcp/dist/cli.js serve
