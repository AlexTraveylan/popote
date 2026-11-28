# Popote — back-end

API HTTP et serveur MCP de [Popote](../README.md) : stock (cuisine, basiques, petit-déj et goûters, fruits,
consommables de la maison), recettes avec goûts par membre et saisons, « j'ai cuisiné » qui décompte le stock,
suggestions du jour, historique des courses, génération de recettes avec ChatGPT.

- Python 3.14 · FastAPI · SQLModel + SQLite · architecture hexagonale (ports / adapters)
- Génération et retouche de recettes avec OpenAI via `responses.parse` et une sortie Pydantic garantie
- Serveur MCP (SDK `mcp` 2.x) monté sur `/mcp`, pour qu'un Claude prépare les courses
- Outillage : uv, ruff, ty, pytest, prek

## Lancer

Le plus simple, depuis la racine du dépôt : `scripts\start.ps1` (API + front) — voir
[../docs/installation.md](../docs/installation.md).

Back seul :

```powershell
uv sync
copy .env.example .env      # renseigner HOUSEHOLD_MEMBERS et, si voulu, OPENAI_API_KEY
uv run uvicorn main:app --reload
```

API : `http://localhost:8000/docs` · MCP : `http://localhost:8000/mcp`.

## Claude et le MCP

```powershell
claude mcp add --transport http --scope user popote http://localhost:8000/mcp
```

Puis : « Prépare les courses du drive avec Popote ». Détails, outils et accès depuis un autre PC :
[docs/mcp.md](docs/mcp.md).

## Développement

Voir [CLAUDE.md](CLAUDE.md) (commandes, conventions) et [docs/](docs/index.md) (architecture, domaine, API, MCP).

```powershell
.\scripts\validate.ps1      # ruff, ty, pytest
```
