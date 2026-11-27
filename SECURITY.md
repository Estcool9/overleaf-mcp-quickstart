# Politique de sécurité

## Identifiants

- Le mot de passe Overleaf est saisi uniquement sur `https://overleaf.est1.dev`.
- Le bridge ne reçoit que le cookie Overleaf émis après l'authentification navigateur.
- Le cookie est transmis sur HTTPS au callback, vérifié contre `/project`, puis enregistré dans les *personal credential bindings* chiffrés de MCPHub.
- Aucun mot de passe Overleaf ni cookie ne doit être ajouté à GitHub, à une issue, à un prompt, à un rapport ou aux logs.
- Ne jamais rendre public le dossier de données MCPHub, `mcp_settings.json`, le sidecar de credentials, ou le fichier de clé.
- Les tokens MCPHub, cookies, et paramètres d'état OAuth sont des secrets temporaires. NPM access logging est désactivé sur les hôtes concernés.

## Isolation

- MCPHub sélectionne les identifiants depuis le principal authentifié côté serveur ; un utilisateur ne peut pas choisir l'identité d'un autre.
- Chaque utilisateur possède un binding chiffré distinct et un processus stdio distinct.
- Les dossiers de navigateur/synchronisation locaux sont créés sous `/dev/shm`, en permissions 0700, puis supprimés à la fermeture du runtime.

## Signaler un problème

Ne publie pas de cookies, mots de passe, jetons, URLs de callback complètes ou contenu de projets privés. Fournis uniquement les étapes reproductibles et des journaux expurgés.
