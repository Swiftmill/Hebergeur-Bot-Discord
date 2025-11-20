# Hébergeur local de bots Discord

Plateforme locale (Windows) pour gérer l'hébergement de bots Discord avec FastAPI et une interface web simple.

## Prérequis
- Windows 10/11
- Python 3.11+ installé et ajouté au PATH
- Git (optionnel)

## Installation
1. Ouvrez un terminal dans le dossier `.bot-hosting`.
2. Exécutez le script Windows :
   ```bat
   start.bat
   ```
   Cela crée un environnement virtuel, installe les dépendances et lance le serveur sur http://localhost:8000.

## Frontend
Les fichiers statiques sont dans `frontend/`. Ouvrez `frontend/index.html` dans votre navigateur ou servez le dossier via :
```bash
cd frontend
python -m http.server 5500
```
Puis ouvrez http://localhost:5500/index.html.

## Utilisation
1. **Créer un compte** : via la page d'accueil (inscription), ou directement via l'API POST `/api/auth/register`.
2. **Connexion** : POST `/api/auth/login`, le JWT est stocké dans `localStorage` par le frontend.
3. **Créer un bot** : sur `bot_detail.html` sans paramètre, renseignez nom, langage (python/node), entrypoint (ex: `bot.py`), dossier du bot, et token Discord (facultatif). Le token est écrit dans un `.env` dans le dossier du bot.
4. **Démarrer/Arrêter/Redémarrer** : depuis le tableau de bord ou la fiche bot.
5. **Logs** : bouton "Rafraîchir les logs" sur la fiche bot appelle `/api/bots/{id}/logs`.

## Modèles principaux
- **User** : id, username, email, password_hash, created_at
- **Bot** : id, user_id, name, language, entrypoint, working_dir, created_at
- **BotProcess** : id, bot_id, pid, status, last_started_at, last_stopped_at, log_file_path

## Exemple de bot Python
Dans `bots/example_python_bot/` :
- `.env` : renseignez `DISCORD_TOKEN=...`
- `bot.py` : bot minimal utilisant `discord.py`, répond à `!ping` par `Pong`.
Lancez-le manuellement avec `python bot.py` ou en le déclarant dans l'interface.

## API REST
- POST `/api/auth/register`
- POST `/api/auth/login`
- GET `/api/auth/me`
- GET `/api/bots`
- POST `/api/bots`
- GET `/api/bots/{bot_id}`
- PUT `/api/bots/{bot_id}`
- DELETE `/api/bots/{bot_id}`
- POST `/api/bots/{bot_id}/start`
- POST `/api/bots/{bot_id}/stop`
- POST `/api/bots/{bot_id}/restart`
- GET `/api/bots/{bot_id}/status`
- GET `/api/bots/{bot_id}/logs?lines=100`

## Notes de sécurité
- Les mots de passe sont hashés avec bcrypt.
- Le token Discord n'est jamais renvoyé par l'API et est stocké dans un fichier `.env` dans le dossier du bot.

## Structure
```
.bot-hosting/
├─ backend/ (FastAPI)
├─ bots/ (vos bots)
├─ logs/ (sorties stdout/stderr)
├─ frontend/ (HTML/CSS/JS)
├─ requirements.txt
├─ start.bat
└─ README.md
```
