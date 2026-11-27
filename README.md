# Overleaf MCP — installation simple et sécurisée

Connecte ton compte Overleaf à **Claude** ou **ChatGPT/Codex** avec le MCP open-source [overleaf-web-mcp](https://github.com/mhmdaskari/overleaf-web-mcp).

- Documentation upstream : https://mhmdaskari.github.io/overleaf-web-mcp/
- Ce dépôt fournit des exemples de configuration. Il ne collecte aucun mot de passe ni cookie.

## Choisir ton Overleaf

| Compte | URL |
|---|---|
| Instance Est1 | https://overleaf.est1.dev |
| Overleaf public | https://www.overleaf.com |
| Autre instance | Son URL HTTPS |

Tu dois avoir un compte sur l'instance choisie.

## 1. Prérequis

Node.js 20+ et Chrome, Chromium, Edge ou Brave.

```sh
node --version
```

## 2. Connexion Overleaf (sur TON ordinateur)

Le login ouvre un navigateur. Connecte-toi directement sur Overleaf avec ton compte, ton mot de passe/SSO et éventuellement la 2FA. **Ne saisis jamais ton mot de passe dans ChatGPT, Claude, un terminal ou ce dépôt.**

### Windows PowerShell
```powershell
$env:OVERLEAF_BASE_URL = "https://overleaf.est1.dev"
npx -y overleaf-web-mcp login
```

### macOS / Linux
```sh
export OVERLEAF_BASE_URL="https://overleaf.est1.dev"
npx -y overleaf-web-mcp login
```

Pour Overleaf public, remplace l'URL par `https://www.overleaf.com`.

La session est conservée dans le profil local de l'utilisateur. Elle n'est pas envoyée à Est1 ni partagée avec les autres utilisateurs. Reconnecte-toi si Overleaf la fait expirer.

## 3. Claude Desktop

Ajoute ce serveur à la configuration MCP de Claude Desktop (garde les autres entrées existantes) :

```json
{
  "mcpServers": {
    "overleaf": {
      "command": "npx",
      "args": ["-y", "overleaf-web-mcp", "serve"],
      "env": {
        "OVERLEAF_BASE_URL": "https://overleaf.est1.dev"
      }
    }
  }
}
```

Exemple : [config/claude-desktop.example.json](config/claude-desktop.example.json)

Redémarre Claude Desktop et vérifie la connexion avec `auth_status`.

## 4. Claude Code

Commande upstream de base :

```sh
claude mcp add --scope user overleaf -- npx -y overleaf-web-mcp serve
```

Pour une instance autre que www.overleaf.com, configure aussi `OVERLEAF_BASE_URL` dans l'environnement du serveur MCP. Guide : https://mhmdaskari.github.io/overleaf-web-mcp/install/

## 5. ChatGPT Desktop / Codex

Exemple TOML :

```toml
[mcp_servers.overleaf]
command = "npx"
args = ["-y", "overleaf-web-mcp", "serve"]
env = { OVERLEAF_BASE_URL = "https://overleaf.est1.dev" }
```

Exemple : [config/codex-chatgpt.example.toml](config/codex-chatgpt.example.toml).

ChatGPT Desktop/Codex local et ChatGPT web ne sont pas la même méthode de connexion.

## 6. ChatGPT Web (MCP distant via tunnel)

ChatGPT web demande un MCP distant public ou un **Secure MCP Tunnel**. Pour garder les cookies Overleaf sur ton ordinateur, chaque utilisateur doit créer/utiliser son propre tunnel et exécuter localement `tunnel-client`.

1. Connecte-toi localement avec l'étape 2.
2. Dans OpenAI Platform, crée ton tunnel et récupère son `tunnel_id`.
3. Télécharge le `tunnel-client` officiel et configure sa clé runtime localement (ne la publie jamais).
4. Suis le guide : https://developers.openai.com/api/docs/guides/secure-mcp-tunnels
5. Configure le tunnel pour lancer `npx -y overleaf-web-mcp serve`, avec `OVERLEAF_BASE_URL` défini dans l'environnement du processus.
6. Dans ChatGPT : Plugins → + → Add custom MCP server → Connection: Tunnel → sélectionne ton tunnel.

Le tunnel est individuel : ne partage pas sa clé runtime ni son accès. Il ne transfère pas le mot de passe Overleaf ; le MCP local utilise la session créée dans ton navigateur.

## Sécurité et limites

- Le MCP upstream utilise les endpoints web privés d'Overleaf. Ce n'est pas une API officielle ; les endpoints peuvent changer et les conditions d'utilisation peuvent s'appliquer.
- Teste d'abord sur un projet non critique et limite les actions d'écriture.
- Ne partage jamais de mot de passe, cookie, token ou contenu privé dans un prompt, une issue GitHub ou un fichier de configuration partagé.
- Chaque utilisateur conserve ses propres permissions Overleaf.
- Ce dépôt n'héberge pas de service distant multi-utilisateur et ne stocke aucun identifiant Overleaf.

## English

Install the upstream local MCP, sign in to Overleaf in your own browser, and add the local server to Claude Desktop/Code or ChatGPT Desktop/Codex. For ChatGPT web, use your own Secure MCP Tunnel. Your Overleaf password and browser session stay on your own machine.

See the upstream docs for tool details and troubleshooting: https://mhmdaskari.github.io/overleaf-web-mcp/
