# Bridge Overleaf MCP — déploiement Est1

Ce bridge est servi dans un conteneur Docker privé. Il fournit le portail d'association et le callback navigateur ; il ne s'agit pas lui-même du serveur MCP.

## Déploiement courant

- Host : Docker `192.168.10.52`
- Répertoire : `/opt/overleaf-mcp-bridge`
- Service : `overleaf-mcp-auth-bridge`
- Réseau : `mcphub-livesync`
- Bind LAN : `192.168.10.52:8012`
- Health : `http://192.168.10.52:8012/healthz`
- Public portal : `https://mcp.app.est1.dev/overleaf-connect/`
- Overleaf callback : `https://overleaf.est1.dev/mcp-auth/callback`

## Fichiers

- `bridge.py` : portail et callback temporaire, sans logs de requêtes.
- `compose.yaml` : exposition sur le LAN seulement, réseau privé MCPHub, rootfs read-only, capabilities supprimées et healthcheck.
- `overleaf-web-mcp-user.sh` : wrapper stdio qui matérialise un cookie jar et un espace temporaire par runtime authentifié.
- `overleaf-cookie-header-to-jar.mjs` : convertit le cookie browser vers Netscape cookie jar, mode 0600.

## Redéployer le bridge

Copier le dossier vers `/opt/overleaf-mcp-bridge`, puis :

```sh
cd /opt/overleaf-mcp-bridge
docker compose -f compose.yaml up -d --build
docker inspect --format '{{.State.Status}} {{.State.Health.Status}}' overleaf-mcp-auth-bridge
curl -fsS http://192.168.10.52:8012/healthz
```

Le wrapper stdio et le convertisseur Node sont copiés dans le volume de données MCPHub sous `/opt/mcphub/data/`. Le wrapper doit être exécutable en mode 0700.

Ne monte pas le fichier de configuration MCPHub complet, les cookies, les clés de chiffrement ou les fichiers de profil dans ce dépôt. Ne publie pas le port 8012 sur l'Internet public : Nginx Proxy Manager effectue le routage HTTPS.
