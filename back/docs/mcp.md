# Serveur MCP

`src/adapters/driving/mcp_server.py:build_mcp_server` (SDK `mcp` 2.x, `MCPServer`). Monté dans FastAPI :
**`http://localhost:8000/mcp`**, transport streamable HTTP sans état, réponses JSON. Protection DNS rebinding :
hôtes autorisés `MCP_ALLOWED_HOSTS` (localhost par défaut). Pas d'authentification : réservé au réseau local.

Depuis un autre PC : lancer Popote avec `-ExposeApi` (`scripts/start-background.ps1 -ExposeApi`), qui fait écouter
l'API sur toutes les interfaces et ajoute le nom et les IP du PC à `MCP_ALLOWED_HOSTS`, puis ouvrir le port 8000
(`scripts/open-firewall.ps1 -ExposeApi`). URL : `http://<ip-du-serveur>:8000/mcp`.

## Brancher Claude

Claude Code :

```powershell
claude mcp add --transport http --scope user popote http://localhost:8000/mcp
```

Claude Desktop (connecteur local via `mcp-remote`) dans `claude_desktop_config.json` :

```json
{ "mcpServers": { "popote": { "command": "npx", "args": ["-y", "mcp-remote", "http://localhost:8000/mcp"] } } }
```

## Outils

| Outil | Rôle |
|---|---|
| `get_shopping_context` | Tout pour préparer les courses (voir `domain.md`, contexte de courses) |
| `list_available_ingredients` | Ingrédients dispo + à racheter par circuit (drive, marché, autre) |
| `list_recipes(member?, tag?, quick_only?, season?)` | Vue compacte des recettes, avec `seasons` |
| `suggest_recipes(member?, cookable_only=true, quick_only?, liked_only?, tag?, season?, limit?)` | Idées du jour classées ; `cookable` = tout est à la maison, `missing` sinon |
| `mark_cooked(recipe_id, member, servings?, cooked_on?)` | « J'ai cuisiné ça » : décompte la famille cuisine du stock |
| `set_recipe_preference(recipe_id, member, likes?, dislikes?)` | J'aime / j'aime pas ; `deleted=true` si tous les membres n'aiment pas |
| `get_recipe(recipe_id)` | Recette complète |
| `add_recipe(recipe, fans?)` | Ajouter une recette discutée avec l'utilisateur (source `claude`) |
| `update_recipe(recipe_id, recipe)` | Remplacer le contenu |
| `record_shopping_trip(store, items, shopped_on?, channel?, total?, notes?)` | Historique + réassort automatique du stock |
| `get_purchase_history(query?, limit?)` | Produits achetés (ex. « pain de mie ») |
| `update_stock_item(name, quantity?, unit?, running_low?, expires_on?, kind?, category?, channel?, min_quantity?, refill_quantity?)` | Mettre à jour ou créer un article ; `kind`/`category`/`channel` vides = inchangés (ou défauts `autre`, circuit déduit de `kind` à la création) ; seul `ingredient` garde une quantité, sans quantité un article est rangé en `basique` (`StockItem.follow_kind_tracking`) ; `min_quantity` = stock minimum (cuisine), en dessous l'article est « sous le minimum » dans la liste à racheter ; `refill_quantity` = quantité à avoir après les courses (`to_buy_quantity` dans `to_buy_*`) |
| `add_household_note(text, author?)` | Mémoriser une préférence |
| `get_cooking_history(days?)` | Repas réellement cuisinés |
| `plan_meal(planned_on, slot, recipe_id, cook?)`, `list_planned_meals(days?)`, `unplan_meal(meal_id)` | Planning de la semaine : les repas prévus alimentent `to_buy_for_plan` (le front ne l'affiche pas) |

Mode d'emploi côté utilisateur et skills Claude : [../../docs/utiliser-avec-claude.md](../../docs/utiliser-avec-claude.md).

## Parcours « faire les courses »

1. `get_shopping_context` → manques par circuit, repas prévus et leurs manques, habitudes réelles, notes, produits préférés.
   Courses de la semaine : choisir les repas (notes du foyer pour les repas pris à la maison, `member_tastes`,
   `most_cooked_recently`, éviter `skipped_planned_meals`), les `plan_meal`, puis relire le contexte :
   `to_buy_for_plan` donne les quantités à acheter.
2. Remplir le panier du drive avec `to_buy_drive` + manques des repas prévus, en privilégiant `preferred_products`.
   Ne jamais ajouter `to_buy_fresh_market` (fruits frais, marché) ni `to_buy_other` (autre fournisseur).
3. Après validation du panier par l'utilisateur : `record_shopping_trip` avec, pour chaque ligne,
   `product_name` (libellé exact du magasin), `stock_name` (nom générique), `kind`, `category`, `packs`,
   `pack_quantity` + `pack_unit` quand c'est mesurable, `unit_price`, `expires_on` si connu. Article du stock en
   tranches / pièces : `pack_quantity` dans cette unité (libellé ou fiche produit) ; sinon le service lit « N tranches »
   / « N pièces » dans `product_name` (`units.py:count_in_label`).
