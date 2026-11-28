# Popote

Application locale qui gère la cuisine d'un foyer, pensée pour le téléphone :

- **On mange quoi ?** : les recettes faisables avec ce qu'il y a à la maison, un compteur, « j'ai cuisiné ça » qui
  décompte le stock, et une idée de recette proposée par ChatGPT à partir du stock et des goûts de chacun.
- **Recettes** : saisons, tags, « j'aime » / « j'aime pas » par membre (une recette que tout le monde rejette est
  supprimée).
- **Stock** : familles (cuisine, basiques, petit-déj et goûters, fruits, maison), case « bientôt plus », suppression en
  glissant.
- **Courses** : ce qu'il faut racheter par circuit (drive, marché, autre), mémoire du foyer, historique.
- **Serveur MCP** : un Claude peut lire tout le contexte et préparer les courses du drive, puis enregistrer ce qui a
  été acheté.

Pas de comptes : chaque appareil choisit qui il est (gardé dans le navigateur). Tout tourne sur un PC du réseau local.

## Contenu du dépôt

| Dossier | Rôle | Doc |
|---|---|---|
| [`back/`](back/) | API FastAPI + serveur MCP (`/mcp`) + SQLite. Python 3.14, uv, architecture hexagonale | [back/README.md](back/README.md), [back/docs/](back/docs/index.md) |
| [`front/`](front/) | Interface React 19 + Vite + Effect, servie sur le port 5173 | [front/README.md](front/README.md) |
| [`scripts/`](scripts/) | Installation, lancement, démarrage automatique, sauvegarde (PowerShell, Windows) | [docs/exploitation.md](docs/exploitation.md) |
| [`docs/`](docs/) | Installation sur un nouveau PC, exploitation, Claude, fonctionnement et choix | voir ci-dessous |
| [`.claude/skills/`](.claude/skills/), [`.mcp.json`](.mcp.json) | Skills Claude (courses, cuisine, recettes, exploitation) et config MCP du projet | [docs/utiliser-avec-claude.md](docs/utiliser-avec-claude.md) |

Le « MCP » n'est pas un programme à part : il est servi par le back-end, sur `http://<pc>:8000/mcp`. Pour brancher
Claude : `scripts\install-claude.ps1` (voir [docs/utiliser-avec-claude.md](docs/utiliser-avec-claude.md)).

## Documentation

| Doc | Pour quoi faire |
|---|---|
| [docs/installation.md](docs/installation.md) | Installer Popote sur un PC Windows toujours allumé, pas à pas |
| [docs/exploitation.md](docs/exploitation.md) | Démarrer, arrêter, mettre à jour, sauvegarder, dépanner, brancher Claude |
| [docs/utiliser-avec-claude.md](docs/utiliser-avec-claude.md) | Brancher Claude (MCP + skills) et s'en servir : courses, « on mange quoi ? », recettes |
| [docs/fonctionnement.md](docs/fonctionnement.md) | Ce que fait l'app, ses règles métier et pourquoi ces choix |
| [CLAUDE.md](CLAUDE.md) | Consignes pour une session Claude Code qui travaille sur ce dépôt |

## Démarrage rapide (Windows)

```powershell
git clone https://github.com/AlexTraveylan/popote
cd popote
powershell -ExecutionPolicy Bypass -File .\scripts\install.ps1
powershell -ExecutionPolicy Bypass -File .\scripts\restore-private.ps1 -Source E:\     # données de la clé USB
powershell -ExecutionPolicy Bypass -File .\scripts\start.ps1
```

Le téléphone ouvre `http://<ip-du-pc>:5173` (même Wi-Fi). Détails : [docs/installation.md](docs/installation.md).

## Ce qui n'est jamais sur GitHub

`back/.env` (membres du foyer, clé OpenAI), `back/data/` (base SQLite, seed privé), `logs/`, `backups/`.
Ils passent d'un PC à l'autre avec `scripts/backup-private.ps1` et `scripts/restore-private.ps1`.

## Historique

Ce dépôt réunit `popote-back` et `popote-front` (historiques git conservés sous `back/` et `front/`).
