# CLAUDE.md - Popote (monorepo)

Application locale de gestion de cuisine d'un foyer : API + serveur MCP (`back/`), interface mobile (`front/`),
scripts Windows d'exploitation (`scripts/`). Lire [docs/fonctionnement.md](docs/fonctionnement.md) pour les règles
métier et la raison des choix avant de changer un comportement.

## Carte

| Où | Quoi | Consignes |
|---|---|---|
| `back/` | FastAPI, SQLModel/SQLite, MCP (`/mcp`), OpenAI, Python 3.14 + uv, hexagonal | [back/CLAUDE.md](back/CLAUDE.md), [back/docs/index.md](back/docs/index.md) |
| `front/` | React 19, Vite, TypeScript, Effect, TanStack Query | [front/CLAUDE.md](front/CLAUDE.md) |
| `scripts/` | PowerShell 5.1 (Windows) : install, start, start-background, stop, status, autostart, pare-feu, sauvegarde, restauration, update, validate | [docs/exploitation.md](docs/exploitation.md) |
| `docs/` | Installation d'un nouveau PC, exploitation, Claude (MCP + skills), fonctionnement | — |
| `.claude/skills/`, `.mcp.json` | Skills Popote pour Claude et config MCP du projet | [docs/utiliser-avec-claude.md](docs/utiliser-avec-claude.md) |

## Commandes

- Tout vérifier : `powershell -ExecutionPolicy Bypass -File .\scripts\validate.ps1`
- Lancer pour développer : `.\scripts\start.ps1 -Dev`
- Lancer comme en production : `.\scripts\start-background.ps1` (puis `status.ps1`, `stop.ps1`)
- Back seul / front seul : voir les CLAUDE.md des sous-dossiers.

## Règles

- Le dépôt est **public** : ne jamais committer `back/.env`, `back/data/`, `logs/`, `backups/`, ni de nom, note,
  achat ou préférence réels du foyer. Les exemples et tests utilisent des membres fictifs (`Alex`, `Sam`).
- Avant chaque commit : `scripts\validate.ps1` vert.
- Chaque évolution met à jour la doc concernée (`back/docs/*`, `docs/fonctionnement.md` si une règle métier change,
  `docs/exploitation.md` si un script change) et le CHANGELOG du sous-projet, avec un bump de version
  (`uv version --bump` dans `back`, `npm version --no-git-tag-version` dans `front`).
- Scripts PowerShell : compatibles Windows PowerShell 5.1, enregistrés en UTF-8 avec BOM et fins de ligne CRLF ;
  appeler `npm.cmd` (pas `npm`, bloqué par la politique d'exécution par défaut).
- Un outil MCP ajouté ou modifié → mettre à jour `back/docs/mcp.md`, `docs/utiliser-avec-claude.md` et le skill concerné
  (`.claude/skills/popote-*/SKILL.md`).
- Messages de commit en français, préfixe conventionnel (`feat:`, `fix:`, `docs:`, `chore:`).

## Données privées en exploitation

Sur le PC serveur : `back\.env` (membres, clé OpenAI, modèle), `back\data\popote.db` (toute la vie de l'app),
`back\data\private_seed.json`. Sauvegarde : `scripts\backup-private.ps1`. Ne jamais afficher la clé OpenAI.
