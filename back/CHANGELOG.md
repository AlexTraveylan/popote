# Changelog

## 0.8.0 — 2026-12-01

- Cuisine : `running_low` toujours faux (`follow_kind_tracking`) ; la quantité et `min_quantity` décident du
  réachat. MCP : « il n'y a plus de X » en cuisine = `quantity=0`.

## 0.7.0 — 2026-11-30

- Stock : seuil `min_quantity` (cuisine) ; en dessous, `below_minimum` et l'article passe à racheter avec la raison
  « sous le minimum » (`ToBuyItem` porte `quantity`, `unit`, `min_quantity`). MCP `update_stock_item(min_quantity)`.

## 0.6.0 — 2026-11-29

- Suppression de la notion « sait faire » (`Recipe.cooks`) : retirée du modèle, de l'API (`cooks`, `can_cook`), du MCP
  (`add_recipe`, `RecipeOverview`) et du contexte de courses (`MemberTaste.can_cook`). Les anciennes valeurs en base
  ou dans le seed privé sont ignorées à la lecture. `RecipeService.set_members` devient `set_fans`.

## 0.5.0 — 2026-11-29

- Stock : la famille décide du suivi (`StockItem.follow_kind_tracking`) : seul `ingredient` garde quantité, unité et
  date ; un ingrédient sans quantité est rangé en `basique`.
- Génération : `use_stock=false` passe en mode exploration (`GenerationContext.explore`, ni stock ni ingrédients à
  finir dans le contexte).

## 0.4.1 — 2026-11-28

- MCP `update_stock_item` : paramètres `kind`, `category` et `channel` pour classer un article (création ou mise à
  jour) ; `running_low` n'était pas pris en compte quand l'article était créé.

## 0.4.0 — 2026-11-28

- Outils MCP `suggest_recipes` (idées du jour, `cookable_only`), `mark_cooked` (« j'ai cuisiné ») et
  `set_recipe_preference` (j'aime / j'aime pas, suppression si personne n'aime). Instructions MCP complétées.

## 0.3.1 — 2026-11-28

- Intégré au monorepo `popote` (dossier `back/`) ; scripts de lancement déplacés à la racine.
- Modèle OpenAI par défaut : `gpt-6.1-terra` (`gpt-5-mini` est déprécié).
- Doc MCP : accès depuis un autre PC du réseau (`-ExposeApi`).

## 0.3.0 — 2026-11-27

- « J'aime pas » par membre (`Recipe.dislikes`), exclusif avec « j'aime » ; la recette est supprimée quand tous les
  membres n'aiment pas. `PUT /recipes/{id}/preferences` renvoie `{recipe, deleted}`.
- Suggestions : cache les recettes que le membre n'aime pas, filtre `liked` (remplace `mine`), plus de bonus « sait la faire ».
- `availability.cookable` : tous les ingrédients requis sont à la maison.
- « J'ai cuisiné » ne décompte plus que la famille cuisine ; les basiques restent manuels.
- Génération : demande facultative, `stock_only` (rien à acheter) et goûts des membres dans le contexte.

## 0.2.0 — 2026-11-21

- Saisons des recettes (`seasons` : printemps, été, automne, hiver, plusieurs possibles ; vide = toute l'année),
  remplacent le tag `saison`.
- Filtre `season` sur `/api/recipes`, `/api/suggestions` et l'outil MCP `list_recipes`.
- Suggestions : bonus pour les recettes de la saison visée, pénalité pour celles d'une autre saison.
- Génération ChatGPT pour une saison donnée (saison du jour par défaut), qui renvoie aussi les saisons.
- Seed : saisons des 40 recettes.

## 0.1.0 — 2026-11-21

- Première version : stock par familles (cuisine, basiques, petit-déj et goûters, fruits, maison) et par circuit
  d'achat (drive, marché, autre fournisseur), case « bientôt plus », dates limites.
- Recettes par membre (sait la faire / aime), tags (rapide, péruvien, poisson, végétarien…), CRUD.
- « J'ai cuisiné » : décompte du stock avec conversions d'unités et annulation.
- Suggestions du jour classées (disponibilité, ingrédients à finir vite, variété, goûts du membre).
- Génération et retouche de recettes avec OpenAI (`responses.parse`, sortie Pydantic).
- Serveur MCP : contexte de courses, enregistrement des courses avec réassort, historique d'achats, notes du foyer.
- Seed : 40 recettes, garde-manger de base ; seed privé local (non versionné).
