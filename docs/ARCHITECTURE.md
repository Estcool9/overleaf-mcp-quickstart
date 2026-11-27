# Architecture du service Overleaf MCP Est1

## Parcours d'authentification

```text
Claude / ChatGPT
   │  MCP Streamable HTTP + OAuth (MCPHub)
   ▼
https://mcp.app.est1.dev/mcp
   │  MCPHub auth, principal utilisateur
   ▼
Serveur stdio overleaf-web-mcp (un runtime par username MCPHub)
   │  Binding chiffré propre à cet utilisateur
   ▼
OVERLEAF_COOKIE_HEADER
   │  Converti en cookie jar local mode 0600
   ▼
Overleaf CE https://overleaf.est1.dev
```

## Liaison du compte Overleaf

1. L'utilisateur ouvre `/overleaf-connect/` sur la même origine que MCPHub et s'authentifie avec MCPHub.
2. Le bridge appelle `GET /api/auth/user` (JWT) ou `GET /api/better-auth/user` (session BetterAuth) pour déterminer le principal depuis la session réelle. Aucun username fourni dans le corps ne peut sélectionner un autre compte.
3. Le bridge génère un état aléatoire à usage unique, stocké en mémoire 10 minutes et associé à ce principal et à son credential MCPHub.
4. Le navigateur est redirigé vers le login Overleaf avec le callback `/mcp-auth/callback?state=...` comme retour.
5. L'utilisateur saisit son mot de passe, son SSO ou sa 2FA exclusivement sur Overleaf.
6. Le callback reçoit le cookie Overleaf du navigateur, vérifie que `GET /project` révèle une page authentifiée, puis appelle `PUT /api/credentials/overleaf` sous l'identité MCPHub mémorisée.
7. MCPHub chiffre le binding avec AES-256-GCM et le lie au serveur `overleaf` et au username MCPHub. Le cookie n'est jamais écrit dans Git, dans la configuration serveur en clair, ni dans les logs d'accès.

## Isolation du runtime

MCPHub crée un processus stdio séparé par `(server, username)`. Le wrapper crée à chaque lancement un dossier aléatoire sous `/dev/shm/overleaf-web-mcp/` et y place :

- le cookie jar mode 0600 ;
- le profil de configuration MCP/Chromium ;
- le HOME temporaire ;
- le dossier de synchronisation local.

Le répertoire est supprimé à l'arrêt du processus. Les fichiers locaux de deux utilisateurs ne sont pas partagés. L'identité Overleaf et les projets accessibles sont contrôlés par la session enregistrée, non par le nom fourni par le client MCP.

## Routage et réseau

- `mcp.app.est1.dev` reste le point d'accès HTTPS MCPHub.
- `mcp.app.est1.dev/overleaf-connect/` est routé vers le bridge Docker privé en port 8012.
- `overleaf.est1.dev/mcp-auth/` est routé vers ce même bridge pour le callback de l'authentification.
- Le bridge est bindé sur `192.168.10.52:8012`, pas sur toutes les interfaces et pas sur Internet directement.
- Le bridge communique avec MCPHub via le réseau Docker `mcphub-livesync`.
- Les journaux d'accès NPM sont désactivés sur les hôtes MCPHub et Overleaf, car les URI de login/callback portent des paramètres OAuth temporaires.

## Configuration MCPHub attendue

Extrait conceptuel (la configuration installée contient aussi les autres serveurs et paramètres de l'instance) :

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
        {
          "target": "env",
          "name": "OVERLEAF_COOKIE_HEADER"
        }
      ]
    }
  }
}
```

L'enregistrement OAuth dynamique est ouvert afin que ChatGPT et Claude puissent enregistrer leur client public. Cela ne rend pas l'accès MCP anonyme : `/oauth/authorize` redirige les personnes non connectées vers `/login`. Le test effectué a confirmé DCR HTTP 201, puis le retour d'une requête d'autorisation non authentifiée vers `/login`.

## Limites et exploitation

- Seul `https://overleaf.est1.dev` est pris en charge pour le moment.
- Le bridge conserve les états de login en mémoire ; un redémarrage pendant la phase de liaison impose de recommencer.
- La session peut expirer ou être révoquée ; l'utilisateur doit relancer la liaison.
- Les cookies ne doivent jamais être affichés, exportés, inclus dans les tickets ou dans les journaux.
- Les bindings chiffrés dépendent de la clé MCPHub persistée. Sauvegarder séparément la clé et le volume de données MCPHub ; ne jamais pousser ces sauvegardes sur le dépôt public.
- Un véritable login Overleaf doit être réalisé par chaque personne sur la page officielle. Aucun test du dépôt n'utilise ou ne stocke un mot de passe d'utilisateur.
