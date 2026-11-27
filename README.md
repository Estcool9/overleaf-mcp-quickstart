# Overleaf MCP Est1 — pour Claude et ChatGPT

Un point d'accès MCP distant à l'instance Overleaf Est1, avec **une identité Overleaf séparée pour chaque utilisateur**.

- Portail de liaison Overleaf : **https://mcp.app.est1.dev/overleaf-connect/**
- Serveur MCP distant : **https://mcp.app.est1.dev/mcp**
- Instance Overleaf prise en charge : **https://overleaf.est1.dev**
- Dépôt du déploiement : https://github.com/Estcool9/overleaf-mcp-quickstart

## Démarrage d'un nouvel utilisateur

1. Ouvre https://mcp.app.est1.dev/ et crée ton compte MCPHub (ou connecte-toi).
2. Ouvre https://mcp.app.est1.dev/overleaf-connect/ et connecte-toi à MCPHub si nécessaire.
3. Clique sur **Continuer vers Overleaf**. La page de connexion officielle `overleaf.est1.dev` s'ouvre : connecte-toi avec TON compte Overleaf, ton SSO ou ta 2FA.
4. Après connexion, Overleaf revient automatiquement au portail et la session est associée à ton compte MCPHub.
5. Ajoute ensuite l'URL MCP ci-dessus à Claude ou à ChatGPT et termine l'autorisation OAuth avec ton compte MCPHub.

**Ne communique jamais ton mot de passe Overleaf à ChatGPT, Claude, MCPHub, un administrateur ou ce dépôt.** Le mot de passe est saisi uniquement sur la page Overleaf. Le connecteur transmet seulement le cookie de session du navigateur au callback HTTPS, vérifie la session, puis l'enregistre dans le stockage chiffré individuel de MCPHub.

## Connexion depuis Claude

Les connecteurs MCP distants sont disponibles dans Claude, Claude Desktop et Cowork selon les offres et restrictions du compte.

1. Dans Claude, ouvre **Customize → Connectors**.
2. Sélectionne **Add → Custom → Web** (le libellé peut varier selon l'interface).
3. Nom : `Overleaf Est1`.
4. URL : `https://mcp.app.est1.dev/mcp`.
5. Choisis une authentification avec connexion OAuth. Pour le client OAuth, choisis **Register automatically** lorsque Claude propose cette option.
6. Termine la connexion sur la page MCPHub. Utilise le même compte MCPHub que celui auquel tu as lié Overleaf.
7. Active le connecteur dans la conversation.

Documentation officielle : https://support.claude.com/en/articles/11175166-get-started-with-custom-connectors-using-remote-mcp

## Connexion depuis ChatGPT

ChatGPT n'autorise pas les connecteurs MCP distants personnalisés sur toutes les offres. Au moment de la dernière vérification, le Centre d'aide OpenAI indique la prise en charge des connexions MCP personnalisées dans ChatGPT Web pour **Business et Enterprise/Edu**, avec des contrôles d'espace de travail.

Sur un espace de travail autorisé :

1. Ouvre **Plugins**.
2. Sélectionne **+ → Add custom MCP server**.
3. Nom : `Overleaf Est1`.
4. URL publique HTTPS : `https://mcp.app.est1.dev/mcp`.
5. Choisis l'authentification OAuth / Sign in puis termine la connexion MCPHub.
6. Connecte-toi avec le même compte MCPHub que celui lié à Overleaf.

Documentation officielle : https://help.openai.com/en/articles/12584461-connecting-custom-mcp-servers-in-chatgpt

Le serveur est compatible avec le flux OAuth/MCP distant. La possibilité d'ajouter ce serveur depuis une interface ChatGPT dépend toutefois des droits de l'offre et des règles de l'espace de travail OpenAI ; ce dépôt ne peut pas lever ces restrictions.

## Ce qui est isolé par utilisateur

- MCPHub authentifie chaque personne avec son propre compte.
- Les sessions Overleaf sont enregistrées dans les *personal credential bindings* MCPHub, chiffrés AES-256-GCM.
- MCPHub démarre un processus stdio Overleaf distinct par principal authentifié.
- Les répertoires temporaires, profils de navigateur et dossiers de synchronisation locaux sont distincts par runtime, sous `/dev/shm`.
- Les projets, droits, invitations et permissions restent ceux du compte Overleaf de la personne.
- Une personne ne peut pas choisir le nom d'un autre utilisateur pour utiliser son binding.
- Les URL de callback et le portail sont servis en HTTPS. Les journaux d'accès Nginx sont désactivés sur les deux hôtes pour ne pas enregistrer les paramètres OAuth/callback.
- Le callback utilise un état à usage unique, valable 10 minutes, vérifie le cookie auprès d'Overleaf avant stockage et ne journalise pas les cookies ou les jetons.

## Périmètre actuel

Cette instance est configurée pour **Overleaf Est1 uniquement** : `https://overleaf.est1.dev`. Un compte Overleaf sur cette instance est nécessaire. Le serveur n'accepte pas encore les domaines arbitraires comme `www.overleaf.com` ou les installations auto-hébergées externes.

La session Overleaf peut expirer ou être révoquée. Dans ce cas, retourne au portail et relie à nouveau ton compte. Les actions d'écriture, de suppression et de compilation sont disponibles via l'upstream MCP ; vérifie les permissions avant de les utiliser.

## Déploiement (administrateurs)

Le bridge se trouve dans `bridge/`. Sur le Docker host, il est déployé sous `/opt/overleaf-mcp-bridge`, conteneur `overleaf-mcp-auth-bridge`, réseau Docker privé `mcphub-livesync`, écoute LAN `192.168.10.52:8012`. Il n'est pas publié directement sur Internet : Nginx Proxy Manager expose uniquement :

- `mcp.app.est1.dev/overleaf-connect/` → bridge (port 8012)
- `overleaf.est1.dev/mcp-auth/` → bridge (port 8012)

MCPHub continue d'écouter sur `mcp.app.est1.dev` et publie le serveur Overleaf en visibilité `public` avec un modèle d'identifiant personnel obligatoire.

Commandes de contrôle sur le Docker host :

```sh
cd /opt/overleaf-mcp-bridge
docker compose -f compose.yaml ps
docker inspect --format '{{.State.Status}} {{.State.Health.Status}}' overleaf-mcp-auth-bridge
curl -fsS http://192.168.10.52:8012/healthz
docker inspect --format '{{.State.Status}} {{.RestartCount}}' mcphub
```

Ne publie jamais `mcp_settings.json`, `mcp_settings.json.credentials.json`, `mcp_settings.json.credentials.key`, les cookies, les fichiers de profil Chromium, ou des captures contenant des identifiants. Le chiffrement des bindings ne remplace pas la sauvegarde du fichier de clé MCPHub.

## Sources et licence

- MCP upstream : https://github.com/mhmdaskari/overleaf-web-mcp (MIT)
- MCPHub : https://github.com/samanhappy/mcphub
- Guide d'architecture : [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md)
- Sécurité : [SECURITY.md](SECURITY.md)

Le code du bridge ajouté à ce dépôt est sous licence MIT. Les composants upstream conservent leurs licences respectives.
