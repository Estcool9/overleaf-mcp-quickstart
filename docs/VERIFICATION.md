# Vérifications du déploiement

Date : 27 novembre 2026

## Tests effectués

| Élément | Résultat |
|---|---|
| MCPHub après restauration de sa configuration JSON | Running, 0 redémarrage |
| Bridge Docker | Running, healthcheck sain |
| `GET /healthz` du bridge | HTTP 200 |
| `GET /overleaf-connect/` à travers Nginx | HTTP 200 |
| Callback sans état valide | HTTP 400 attendu |
| Démarrage de liaison sans session MCPHub | HTTP 401 attendu |
| Client OAuth dynamique temporaire | HTTP 201 |
| Autorisation MCP sans utilisateur connecté | HTTP 302 vers `/login` |
| Nettoyage du client OAuth de test | HTTP 204 |
| Cookie jar de test synthétique | Créé en mode 0600, puis supprimé |
| Syntaxe Python du bridge | OK |
| Syntaxe shell du wrapper | OK |
| Syntaxe Node du convertisseur de cookies | OK |
| Nginx Proxy Manager | Logs d'accès désactivés sur les hôtes MCPHub et Overleaf |

Le test de cookie utilise une valeur synthétique non authentifiée. Aucun cookie ou mot de passe d'un utilisateur réel n'a été utilisé pour ce test.

## Vérification humaine restante

Le parcours réseau, OAuth, callback et stockage local est prêt. Le test final avec une session Overleaf valide doit être réalisé par chaque utilisateur lui-même : il doit saisir ses identifiants sur la page officielle Overleaf. Le mot de passe ne doit jamais être communiqué à un administrateur ou à un agent.

Après cette première liaison, MCPHub conserve le binding chiffré pour ce compte et crée son runtime individuel lorsque le client MCP appelle Overleaf.

## Incident de configuration réparé

Une première modification de `mcp_settings.json` avait ajouté un caractère parasite à la fin du JSON. MCPHub a alors redémarré en boucle. Le fichier a été restauré depuis la sauvegarde créée avant la modification OAuth, réécrit avec JSON valide et mode 0600, puis MCPHub a redémarré avec succès. L'état final a été recontrôlé : `running`, `RestartCount=0`. La clé de chiffrement et les données d'identifiants n'ont pas été modifiées.
