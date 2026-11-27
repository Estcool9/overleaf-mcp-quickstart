# Overleaf MCP Est1 — Claude & ChatGPT

Un serveur MCP distant pour l'instance Overleaf Est1 avec une **session Overleaf propre à chaque utilisateur**.

- **Portail de liaison :** https://mcp.app.est1.dev/overleaf-connect/
- **URL MCP :** https://mcp.app.est1.dev/mcp
- **Overleaf :** https://overleaf.est1.dev
- **Dépôt de déploiement :** https://github.com/Estcool9/overleaf-mcp-quickstart

## Démarrer

1. Ouvre https://mcp.app.est1.dev/ et crée ton propre compte MCPHub ou connecte-toi.
2. Ouvre https://mcp.app.est1.dev/overleaf-connect/ et authentifie-toi à MCPHub.
3. Clique sur **Continuer vers Overleaf**.
4. Sur la page officielle `overleaf.est1.dev`, connecte-toi avec TON compte Overleaf, ton SSO ou ta 2FA.
5. Overleaf revient automatiquement au portail. La liaison est alors enregistrée dans ton compte MCPHub.
6. Ajoute `https://mcp.app.est1.dev/mcp` à Claude ou ChatGPT, puis termine l'autorisation OAuth avec le même compte MCPHub.

**Ne transmets jamais ton mot de passe Overleaf à ChatGPT, Claude, MCPHub, un administrateur ou ce dépôt.** Le mot de passe est saisi uniquement sur le site Overleaf. Notre bridge ne reçoit que le cookie de session renvoyé par le navigateur après une connexion réussie.

## Connecter Claude

Les connecteurs MCP distants sont disponibles dans Claude, Claude Desktop et Cowork selon les offres et restrictions du compte.

1. Dans Claude, ouvre **Customize → Connectors**.
2. Choisis **Add → Custom → Web** (les libellés peuvent varier).
3. Nom : `Overleaf Est1`.
4. URL : `https://mcp.app.est1.dev/mcp`.
5. Active une authentification avec connexion OAuth. Pour le client OAuth, choisis **Register automatically** lorsque cette option est proposée.
6. Termine la connexion sur MCPHub avec ton compte utilisateur.
7. Active le connecteur dans la conversation.

Guide officiel : https://support.claude.com/en/articles/11175166-get-started-with-custom-connectors-using-remote-mcp

## Connecter ChatGPT

La prise en charge des serveurs MCP personnalisés dans ChatGPT Web dépend de l'offre et des autorisations de l'espace de travail. Au moment de la dernière vérification, le Centre d'aide OpenAI indique les connexions MCP personnalisées pour ChatGPT **Business et Enterprise/Edu** ; les administrateurs peuvent limiter qui crée ou publie les connecteurs.

Dans un espace de travail autorisé :

1. Ouvre **Plugins**.
2. Sélectionne **+ → Add custom MCP server**.
3. Nom : `Overleaf Est1`.
4. URL HTTPS : `https://mcp.app.est1.dev/mcp`.
5. Choisis OAuth / Sign in.
6. Termine la connexion sur la page MCPHub avec ton compte utilisateur.

Guide officiel : https://help.openai.com/en/articles/12584461-connecting-custom-mcp-servers-in-chatgpt

Le serveur prend en charge le flux OAuth/MCP distant. Ce dépôt ne peut cependant pas débloquer les restrictions de formule ou de workspace imposées par OpenAI.

## Isolation et confidentialité

- Chaque personne utilise son propre compte MCPHub.
- MCPHub chiffre les *personal credential bindings* avec AES-256-GCM.
- MCPHub démarre un processus Overleaf distinct par principal authentifié.
- Le cookie jar, le profil de configuration et les fichiers de synchronisation temporaires sont créés dans un dossier aléatoire distinct sous `/dev/shm` pour chaque runtime.
- Les autorisations de projets restent celles du compte Overleaf lié.
- Les états de liaison sont aléatoires, à usage unique et expirent après 10 minutes.
- Le bridge n'écrit aucun cookie, mot de passe, token ou état dans ses logs. Les journaux d'accès Nginx sont désactivés sur les hôtes MCPHub et Overleaf afin de ne pas enregistrer les paramètres OAuth/callback.
- L'administrateur de l'hôte Docker reste un administrateur de confiance : cette isolation est au niveau des identités/processus MCPHub, pas un conteneur Linux distinct par personne.

## Périmètre actuel

Cette instance accepte actuellement **Overleaf Est1 uniquement** : `https://overleaf.est1.dev`. Il faut un compte sur cette instance. Les comptes Overleaf publics (`www.overleaf.com`) et les autres instances auto-hébergées ne sont pas encore configurés.

Une session Overleaf peut expirer ou être révoquée. Dans ce cas, retourne au portail et relie à nouveau ton compte. Les outils d'écriture, de suppression et de compilation peuvent modifier tes projets : vérifie les actions avant de les autoriser.

## Déploiement

- Code du bridge : [bridge/](bridge/)
- Architecture : [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md)
- Vérifications réalisées : [docs/VERIFICATION.md](docs/VERIFICATION.md)
- Politique de sécurité : [SECURITY.md](SECURITY.md)

Sur le Docker host, le bridge est déployé sous `/opt/overleaf-mcp-bridge`, conteneur `overleaf-mcp-auth-bridge`, réseau Docker privé `mcphub-livesync`, écoute LAN `192.168.10.52:8012`. Il n'est pas directement exposé sur Internet : Nginx Proxy Manager ne publie que les deux routes de liaison et callback nécessaires.

Contrôles d'exploitation :

```sh
cd /opt/overleaf-mcp-bridge
docker compose -f compose.yaml ps
docker inspect --format '{{.State.Status}} {{.State.Health.Status}}' overleaf-mcp-auth-bridge
curl -fsS http://192.168.10.52:8012/healthz
docker inspect --format '{{.State.Status}} {{.RestartCount}}' mcphub
```

**Ne publie jamais** `mcp_settings.json`, `mcp_settings.json.credentials.json`, `mcp_settings.json.credentials.key`, les cookies, les profils Chromium ou les sauvegardes MCPHub.

## Sources et licences

- Connecteur upstream : https://github.com/mhmdaskari/overleaf-web-mcp (MIT)
- MCPHub : https://github.com/samanhappy/mcphub
- Le code du bridge ajouté à ce dépôt est sous licence MIT ; les composants upstream conservent leurs licences.
