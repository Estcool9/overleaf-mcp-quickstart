#!/bin/sh
# Host-neutral stdio launcher for one authenticated Overleaf identity.
set -eu
umask 077

: "${OVERLEAF_BASE_URL:=https://www.overleaf.com}"
: "${OVERLEAF_RUNTIME_ROOT:=/dev/shm/overleaf-web-mcp}"
: "${OVERLEAF_COOKIE_HELPER:=/usr/local/lib/overleaf-mcp/cookie-header-to-jar.mjs}"
: "${OVERLEAF_MCP_CLI:=/usr/local/lib/node_modules/overleaf-web-mcp/dist/cli.js}"

case "$OVERLEAF_BASE_URL" in
  https://*|http://*) ;;
  *) echo "OVERLEAF_BASE_URL must be an HTTP(S) URL" >&2; exit 64 ;;
esac

if [ ! -r "$OVERLEAF_COOKIE_HELPER" ]; then
  echo "Cookie helper not found: $OVERLEAF_COOKIE_HELPER" >&2
  exit 66
fi
if [ ! -r "$OVERLEAF_MCP_CLI" ]; then
  echo "Overleaf MCP CLI not found: $OVERLEAF_MCP_CLI" >&2
  exit 66
fi

mkdir -p "$OVERLEAF_RUNTIME_ROOT"
chmod 0700 "$OVERLEAF_RUNTIME_ROOT"
USER_ROOT="$(mktemp -d "$OVERLEAF_RUNTIME_ROOT/session.XXXXXXXX")"
chmod 0700 "$USER_ROOT"

cleanup() {
  rm -rf -- "$USER_ROOT"
}
trap cleanup EXIT HUP INT TERM

mkdir -p "$USER_ROOT/config" "$USER_ROOT/files" "$USER_ROOT/home"
chmod 0700 "$USER_ROOT/config" "$USER_ROOT/files" "$USER_ROOT/home"

export OVERLEAF_BASE_URL
export HOME="$USER_ROOT/home"
export XDG_CONFIG_HOME="$USER_ROOT/config"
export OVERLEAF_COOKIE_JAR_FILE="$USER_ROOT/cookies.txt"
export OVERLEAF_LOCAL_READ_ROOTS="${OVERLEAF_LOCAL_READ_ROOTS:-$USER_ROOT/files}"
export OVERLEAF_LOCAL_WRITE_ROOTS="${OVERLEAF_LOCAL_WRITE_ROOTS:-$USER_ROOT/files}"

if [ -n "${OVERLEAF_COOKIE_HEADER:-}" ]; then
  node "$OVERLEAF_COOKIE_HELPER" "$OVERLEAF_COOKIE_JAR_FILE"
  # Keep the credential out of the MCP server's inherited environment.
  unset OVERLEAF_COOKIE_HEADER
else
  # Let the stdio server start before the user links a session; auth_status
  # will report an unauthenticated session until the host injects one.
  printf '# Netscape HTTP Cookie File\n' > "$OVERLEAF_COOKIE_JAR_FILE"
  chmod 0600 "$OVERLEAF_COOKIE_JAR_FILE"
fi

node "$OVERLEAF_MCP_CLI" serve
