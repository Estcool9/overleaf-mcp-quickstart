# Architecture du service Overleaf MCP Est1

## Parcours d'authentification

```text
Claude / ChatGPT
   │ MCP Streamable HTTP + OAuth (MCPHub)
   ▼
https://mcp.app.est1.dev/mcp
   │ principal utilisateur authentifié
   ▼
Processus stdio overleaf-web-mcp (un runtime par username MCPHub)
   │ binding chiffré individuel
   ▼
OVERLEAF_COOKIE_HEADER
   │ conversion locale en cookie jar mode 0600
   ▼
Overleaf CE https://overleaf.est1.dev
```

## Liaison d'un compte Overleaf

1. L'utilisateur ouvre `/overleaf-connect/` sur la même origine que MCPHub et s'authentifie à MCPHub.
2. Le bridge valide son identité via le JWT MCPHub ou son cookie BetterAuth. Aucun username fourni dans le formulaire ne peut sélectionner un autre compte.
3. Un état aléatoire à usage unique est associé au principal et conservé en mémoire pendant 10 minutes.
4. Le navigateur est redirigé vers le login Overleaf avec `/mcp-auth/callback?state=...` comme URL de retour.
5. L'utilisateur saisit son mot de passe, son SSO ou sa 2FA exclusivement sur Overleaf.
6. Le callback reçoit le cookie de session du navigateur, vérifie `GET /project`, puis appelle `PUT /api/credentials/overleaf` sous l'identité MCPHub mémorisée.
7. MCPHub chiffre le binding avec AES-256-GCM et le lie au serveur `overleaf` et au username MCPHub.

## Isolation du runtime

MCPHub démarre un processus stdio séparé par `(server, username)`. Le wrapper crée à chaque lancement un dossier aléatoire sous `/dev/shm/overleaf-web-mcp/` et y place :

- le cookie jar mode 0600 ;
- le profil XDG/Chromium ;
- le HOME temporaire ;
- le dossier de synchronisation local.

Le répertoire temporaire est supprimé à l'arrêt du runtime. Les espaces de synchronisation locaux ne sont pas partagés. L'identité Overleaf effective dépend du binding chiffré, pas d'un paramètre fourni dans l'appel MCP.

## Routage

- `mcp.app.est1.dev` reste le point d'accès MCPHub en HTTPS.
- `mcp.app.est1.dev/overleaf-connect/` route vers le bridge Docker privé sur le port 8012.
- `overleaf.est1.dev/mcp-auth/` route le callback vers ce même bridge.
- Le bridge est bindé sur `192.168.10.52:8012`, pas directement sur Internet.
- Le bridge communique avec MCPHub via le réseau Docker privé `mcphub-livesync`.
- Les journaux d'accès NPM sont désactivés sur les hôtes MCPHub et Overleaf pour ne pas enregistrer les paramètres OAuth et les états de callback.

## Configuration MCPHub installée

Extrait conceptuel (le fichier réel contient aussi le reste de l'instance) :

```json
{
  "systemConfig": {
    "auth": { "allowRegistration": true },
    "routing": { "skipAuth": false },
    "oauthServer": {
      "enabled": true,
      "dynamicRegistration": {
        "enabled": true,
        "requiresAuthentication": false,
        "allowedGrantTypes": ["authorization_code", "refresh_token"]
      }
    }
  },
  "mcpServers": {
    "overleaf": {
      "type": "stdio",
      "command": "/bin/sh",
      "args": ["/app/data/overleaf-web-mcp-user.sh"],
      "enabled": true,
      "owner": "admin",
      "visibility": "public",
      "credentialTemplate": [
        { "target": "env", "name": "OVERLEAF_COOKIE_HEADER" }
      ]
    }
  }
}
```

L'enregistrement OAuth dynamique est ouvert afin que Claude et ChatGPT puissent créer un client public. Cela ne rend pas les outils anonymes : `/oauth/authorize` renvoie un utilisateur non connecté vers `/login`. Un test réel a confirmé l'enregistrement dynamique HTTP 201, puis la redirection d'une requête d'autorisation non authentifiée vers `/login`.

## Limites et exploitation

- Seule l'instance `https://overleaf.est1.dev` est configurée.
- Les états de liaison sont en mémoire ; si le bridge redémarre pendant le login, l'utilisateur recommence.
- Les sessions Overleaf expirent ou peuvent être révoquées ; le compte doit alors être relié à nouveau.
- Les cookies ne doivent jamais être affichés, exportés ou ajoutés à un ticket.
- Les bindings dépendent de la clé de chiffrement MCPHub persistée. Sauvegarder la clé et les données MCPHub séparément du dépôt public.
- L'administrateur de l'hôte Docker reste une autorité de confiance : l'isolation est faite au niveau des identités/processus MCPHub, pas par un conteneur Linux distinct par utilisateur.
