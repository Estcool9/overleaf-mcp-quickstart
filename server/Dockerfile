FROM node:22-bookworm-slim

ARG OVERLEAF_WEB_MCP_VERSION=1.4.1

ENV OVERLEAF_MCP_CLI=/usr/local/lib/node_modules/overleaf-web-mcp/dist/cli.js \
    OVERLEAF_COOKIE_HELPER=/usr/local/lib/overleaf-mcp/cookie-header-to-jar.mjs \
    OVERLEAF_RUNTIME_ROOT=/dev/shm/overleaf-web-mcp \
    OVERLEAF_ALLOWED_EFFECTS=overleaf-read,overleaf-write,compile,local-read,local-write

RUN npm install --global --omit=dev "overleaf-web-mcp@${OVERLEAF_WEB_MCP_VERSION}" \
    && useradd --system --uid 10001 --create-home --home-dir /home/overleaf-mcp --shell /usr/sbin/nologin overleaf-mcp

COPY --chown=10001:10001 server/entrypoint.sh /usr/local/bin/overleaf-mcp-entrypoint.sh
COPY --chown=10001:10001 bridge/overleaf-cookie-header-to-jar.mjs /usr/local/lib/overleaf-mcp/cookie-header-to-jar.mjs

RUN chmod 0755 /usr/local/bin/overleaf-mcp-entrypoint.sh \
    && chmod 0644 /usr/local/lib/overleaf-mcp/cookie-header-to-jar.mjs

USER 10001:10001
ENTRYPOINT ["/usr/local/bin/overleaf-mcp-entrypoint.sh"]
