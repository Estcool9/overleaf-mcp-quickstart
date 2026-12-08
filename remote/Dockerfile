FROM node:22-bookworm-slim AS node
FROM python:3.13-slim-bookworm
ARG OVERLEAF_WEB_MCP_VERSION=1.4.1
COPY --from=node /usr/local/bin/node /usr/local/bin/node
COPY --from=node /usr/local/lib/node_modules/npm /usr/local/lib/node_modules/npm
RUN apt-get update && apt-get install -y --no-install-recommends libatomic1 libstdc++6 ca-certificates && rm -rf /var/lib/apt/lists/* \
    && ln -s ../lib/node_modules/npm/bin/npm-cli.js /usr/local/bin/npm \
    && npm install --global --omit=dev "overleaf-web-mcp@${OVERLEAF_WEB_MCP_VERSION}" \
    && useradd --system --uid 10001 --create-home --home-dir /home/overleaf-mcp --shell /usr/sbin/nologin overleaf-mcp
WORKDIR /opt/overleaf-remote
COPY remote/requirements.txt /tmp/requirements.txt
RUN pip install --no-cache-dir -r /tmp/requirements.txt
COPY --chown=10001:10001 server/entrypoint.sh /usr/local/bin/overleaf-mcp-entrypoint.sh
COPY --chown=10001:10001 bridge/overleaf-cookie-header-to-jar.mjs /usr/local/lib/overleaf-mcp/cookie-header-to-jar.mjs
COPY --chown=10001:10001 remote /opt/overleaf-remote/remote
RUN chmod 0755 /usr/local/bin/overleaf-mcp-entrypoint.sh \
    && chmod 0644 /usr/local/lib/overleaf-mcp/cookie-header-to-jar.mjs \
    && chmod -R u=rwX,go=rX /opt/overleaf-remote/remote
USER 10001:10001
EXPOSE 8013
ENTRYPOINT ["python", "-m", "uvicorn", "remote.app:app_factory", "--factory", "--host", "0.0.0.0", "--port", "8013", "--no-access-log"]
