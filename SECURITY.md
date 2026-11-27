# Politique de sécurité

## Identifiants

- Le mot de passe Overleaf est saisi uniquement sur `https://overleaf.est1.dev`.
- Le bridge ne reçoit que le cookie de session émis après une connexion navigateur.
- Le cookie est envoyé sur HTTPS au callback, vérifié via `/project`, puis enregistré dans le *personal credential binding* chiffré de MCPHub.
- Aucun mot de passe, cookie, jeton ou contenu privé de projet ne doit être ajouté à GitHub, à une issue, à un prompt ou à un journal.
- Ne jamais publier `mcp_settings.json`, `mcp_settings.json.credentials.json`, `mcp_settings.json.credentials.key`, les profils Chromium ou les sauvegardes MCPHub.
- Les états OAuth/callback sont des secrets temporaires. Les journaux d'accès Nginx sont désactivés sur les hôtes Overleaf et MCPHub.

## Isolation

- MCPHub résout l'identité depuis la session/JWT authentifié, pas depuis un username transmis par le client.
- Chaque utilisateur dispose d'un binding chiffré distinct et d'un processus stdio MCP distinct.
- Le cookie jar, le profil Chromium et le dossier local de synchronisation sont créés dans un dossier temporaire distinct sous `/dev/shm`, en permissions 0700, puis nettoyés à la fermeture du runtime.
- L'administrateur du Docker host reste une autorité de confiance. Cette séparation au niveau MCPHub ne constitue pas un conteneur Linux indépendant par utilisateur.

## Signalement

Ne publie pas de mots de passe, cookies, jetons, paramètres de callback complets ou contenu privé de projets. Fournis des étapes reproductibles et des journaux expurgés.
