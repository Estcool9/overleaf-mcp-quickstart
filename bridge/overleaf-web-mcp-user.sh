#!/bin/sh
# MCPHub-specific adapter. The shared runtime implementation lives in server/.
set -eu

: "${OVERLEAF_BASE_URL:?Configure the Overleaf origin}"
export OVERLEAF_BASE_URL
export OVERLEAF_MCP_CLI="${OVERLEAF_MCP_CLI:-/app/data/overleaf-web-mcp/node_modules/overleaf-web-mcp/dist/cli.js}"
export OVERLEAF_COOKIE_HELPER="${OVERLEAF_COOKIE_HELPER:-/app/data/overleaf-cookie-header-to-jar.mjs}"
export OVERLEAF_TOOLSETS="${OVERLEAF_TOOLSETS:-account,projects,files,sync,sections,compile,history}"
# Login is performed in the user's browser through the bridge, not in this container.
export OVERLEAF_ALLOWED_EFFECTS="${OVERLEAF_ALLOWED_EFFECTS:-overleaf-read,overleaf-write,overleaf-delete,project-lifecycle,compile,local-read,local-write}"

exec /bin/sh /app/data/overleaf-mcp-entrypoint.sh
