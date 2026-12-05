# Utiliser Popote avec Claude

Popote expose un **serveur MCP** : Claude peut lire le stock, les recettes, les goûts et l'historique, proposer quoi
cuisiner, noter un repas, et surtout **préparer les courses du drive** puis les enregistrer. Quatre **skills** lui
disent comment s'y prendre. Ce document explique comment tout brancher et comment s'en servir.

## Ce qui est dans le dépôt

| Élément | Où | Rôle |
|---|---|---|
| Serveur MCP | `back/src/adapters/driving/mcp_server.py`, servi sur `http://<pc>:8000/mcp` | Les outils que Claude appelle (liste plus bas) |
| Config MCP du projet | `.mcp.json` | Claude Code ouvert dans ce dépôt propose automatiquement le serveur `popote` (localhost) |
| Skills | `.claude/skills/popote-*/SKILL.md` | Les modes opératoires : courses, cuisine du quotidien, recettes, exploitation |
| Installation côté Claude | `scripts/install-claude.ps1` | Copie les skills dans `~\.claude\skills` et branche le MCP pour toutes les sessions |
| Doc technique du MCP | [back/docs/mcp.md](../back/docs/mcp.md) | Détail des outils et paramètres |

## Brancher Claude

### Claude Code (terminal, VS Code, onglet Code de l'app de bureau)

Sur le PC qui fait tourner Popote :

```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\install-claude.ps1
```

Depuis un autre PC du réseau (le dépôt doit y être cloné, Popote lancé sur le serveur avec `-ExposeApi` et le port
8000 ouvert — voir [installation.md](installation.md#8-brancher-claude-sur-le-mcp)) :

```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\install-claude.ps1 -Server 192.168.1.50   # IP du serveur
```

Le script :

1. copie les 4 skills dans `%USERPROFILE%\.claude\skills\` : ils marchent alors depuis n'importe quel dossier ;
2. enregistre le serveur MCP `popote` pour l'utilisateur (`claude mcp add --transport http --scope user ...`) ;
3. prévient si Popote ne répond pas à l'adresse donnée.

Sans le script, à la main :

```powershell
claude mcp add --transport http --scope user popote http://localhost:8000/mcp
```

Puis copier les dossiers `.claude\skills\popote-*` dans `%USERPROFILE%\.claude\skills\`.

Vérifier : `claude mcp list` → `popote: http://...:8000/mcp (HTTP) - ✓ Connected`. Une session Claude déjà ouverte
ne voit les nouveaux outils qu'après avoir été relancée.

### Claude Desktop (discussion, pas l'onglet Code)

Paramètres → Développeur → Modifier la configuration, puis dans `claude_desktop_config.json` :

```json
{ "mcpServers": { "popote": { "command": "npx", "args": ["-y", "mcp-remote", "http://localhost:8000/mcp"] } } }
```

(remplacer `localhost` par l'IP du serveur depuis un autre PC ; Node.js doit être installé). Les skills de ce dépôt
sont faits pour Claude Code ; dans Claude Desktop, demander simplement en langage naturel, les outils suffisent.

## S'en servir : exemples de demandes

| Je dis… | Skill | Ce que fait Claude |
|---|---|---|
| « Prépare les courses de la semaine » | `popote-courses` | Lit le contexte, propose une liste par rayon (sans fruits frais), attend ton accord |
| « Remplis le panier du drive » | `popote-courses` | Ajoute les produits dans ton navigateur connecté au drive, **sans jamais valider ni payer** ; s'arrête sur un captcha |
| « C'est commandé » / « J'ai fait les courses au marché : … » | `popote-courses` | Enregistre ce qui a été acheté, le stock se met à jour |
| « On mange quoi ce soir ? » / « Une idée rapide avec ce qu'on a ? » | `popote-cuisine` | Recettes faisables tout de suite, classées, avec ce qui manque sinon |
| « J'ai fait le lomo saltado » | `popote-cuisine` | Enregistre le repas, décompte les ingrédients de la famille cuisine |
| « Sam n'aime pas les endives au jambon » | `popote-cuisine` | « J'aime pas » pour Sam ; supprime la recette si personne ne l'aime |
| « Il n'y a plus de sel » | `popote-cuisine` | Coche « bientôt plus » sur le sel |
| « Ajoute cette recette à Popote » (texte, photo, lien) | `popote-recette` | Met la recette au format Popote, te la montre, l'ajoute |
| « Popote ne marche plus » / « Mets Popote à jour » / « Sauvegarde Popote » | `popote-exploitation` | Diagnostique avec `status.ps1` et les journaux, lance le bon script |

Claude choisit le skill tout seul d'après la demande ; on peut aussi le forcer en tapant `/popote-courses` etc.

## Outils MCP

| Outil | Usage |
|---|---|
| `get_shopping_context` | Tout pour préparer les courses : manques par circuit, stock, périmés, habitudes, goûts, notes, produits préférés |
| `list_available_ingredients` | Ce qu'il y a et ce qu'il faut racheter, par circuit |
| `suggest_recipes` | Idées du jour classées, `cookable_only` pour ne garder que le faisable |
| `mark_cooked` | « J'ai cuisiné ça » |
| `set_recipe_preference` | J'aime / j'aime pas |
| `list_recipes`, `get_recipe`, `add_recipe`, `update_recipe` | Recettes |
| `record_shopping_trip`, `get_purchase_history` | Courses enregistrées et produits déjà achetés |
| `update_stock_item` | Mettre à jour ou créer un article (quantité, « bientôt plus », date, famille, rayon, circuit, minimum à garder) |
| `add_household_note` | Mémoriser une préférence du foyer |
| `get_cooking_history` | Repas cuisinés récemment |
| `plan_meal`, `list_planned_meals`, `unplan_meal` | Planning de la semaine, base du calcul des courses (`to_buy_for_plan`) |

## Règles données à Claude

- Ne jamais valider une commande, réserver un créneau payant ou payer : l'humain le fait.
- Captcha ou vérification anti-robot : s'arrêter et demander.
- Fruits frais : jamais au drive (circuit marché). Articles « autre fournisseur » : hors drive.
- Ne pas inventer : chercher les recettes et articles existants avant d'en créer.

## Dépannage

| Symptôme | Piste |
|---|---|
| Claude ne voit pas les outils `popote` | Relancer la session ; `claude mcp list` |
| `popote ... ✗ Failed to connect` | Popote arrêté (`scripts\status.ps1`) ; depuis un autre PC : serveur lancé sans `-ExposeApi` ou port 8000 fermé |
| Erreur « Invalid Host header » / 421 | L'adresse utilisée n'est pas dans `MCP_ALLOWED_HOSTS` : relancer le serveur avec `-ExposeApi` (qui ajoute nom et IP du PC) |
| Les skills ne se déclenchent pas | `install-claude.ps1 -SkillsOnly`, puis relancer Claude ; ou les appeler par `/popote-...` |
