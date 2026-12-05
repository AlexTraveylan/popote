# Domaine

## Stock (`entities/_stock_item.py:StockItem`)

| Champ | Sens |
|---|---|
| `kind` | `ingredient` (cuisine, quantité suivie), `basique` (sel, huile, épices), `petit_dej_gouter` (céréales, biscuits, compotes, yaourts à boire, jus), `fruit`, `maison` (PQ, dentifrice, pastilles, croquettes…) |
| `channel` | Où l'acheter : `drive`, `marche` (défaut des fruits : jamais au drive), `autre` (ex. café, autre fournisseur) |
| `category` | Rayon du magasin, ordonne la liste de courses. Le front ne propose que les rayons qui ont du sens pour la famille |
| `quantity` / `unit` | `None` = non suivi (seul le drapeau compte). Unités normalisées (`units.py`) : g, kg, ml, cl, l, piece… |
| `running_low` | Case « bientôt plus » : l'article part dans la liste à racheter |
| `min_quantity` | Stock minimum à garder (cuisine seulement, même unité que `quantity`) ; en dessous, `below_minimum` |
| `refill_quantity` | Quantité à avoir après les courses (cuisine seulement, même unité) ; `ToBuyItem.to_buy_quantity = refill_quantity - quantity` (`shopping.py:_refill_gap`) |
| `expires_on` | Date limite ; « à finir vite » si ≤ `EXPIRING_SOON_DAYS` jours |

**La famille décide du suivi** (`StockItem.follow_kind_tracking`, appliqué par `StockService.add/update`) : seul
`ingredient` (« Cuisine ») garde quantité, unité et date ; un `ingredient` sans quantité est rangé en `basique` ;
les autres familles n'ont que la case « bientôt plus » (et perdent `min_quantity` / `refill_quantity`) ; en cuisine, `running_low` est
toujours faux (la quantité et le minimum suffisent). Un aliment qui sert en recette
va en cuisine même s'il sert aussi au petit-déj (œufs, bacon, pain de mie) : un seul compteur.

`needs_restock = running_low or quantity <= 0 or quantity < min_quantity`. Raison dans la liste à racheter
(`shopping.py:_restock_reason`) : « épuisé », « sous le minimum », « bientôt fini » ; `ToBuyItem` porte aussi
`quantity`, `unit`, `min_quantity` pour doser l'achat. `restock()` (achat) remet `running_low` à faux, ajoute la quantité
convertie et garde la date la plus proche si du stock restait. Unités incompatibles (`shopping_service.py:_amount_in_stock_unit`) :
nombre de tranches / pièces lu dans le libellé (`units.py:count_in_label`, « 14 tranches » × paquets), sinon nombre de
paquets si l'article est compté en pièces, sinon un article vide prend l'unité de l'achat.

## Correspondance ingrédient ↔ stock (`availability.py`, `names.py`)

Noms normalisés (minuscules, sans accents, ligatures œ→oe, singulier, mots vides retirés).
Correspondance exacte d'abord, sinon l'article du stock doit contenir tous les mots de l'ingrédient
(« crème fraîche » trouve « crème fraîche épaisse », mais « pommes de terre » ne trouve pas « pommes »).

## Cuisiner (`use_cases/cooking_service.py`)

Seuls les articles de la famille `ingredient` sont décomptés ; basiques, petit-déj et maison se gèrent à la main
(« bientôt plus ») et finissent dans `not_counted`.
Portions → facteur `servings / recipe.servings`. Pour chaque ingrédient trouvé : décompte converti (jamais sous 0).
Résultat `CookLog` : `consumed` (restauré par l'annulation), `not_counted` (non suivi ou unité incompatible),
`missing` (absent du stock).

## Goûts (`Recipe.fans`, `Recipe.dislikes`)

« J'aime » et « j'aime pas » s'excluent (`Recipe.set_preference`). Les suggestions d'un membre cachent les recettes
qu'il n'aime pas ; `only_liked` ne garde que celles qu'il aime. Quand tous les membres du foyer n'aiment pas une
recette, `RecipeService.set_preference` la supprime et renvoie `PreferenceOutcome(deleted=True)`.

## Saisons (`entities/_recipe.py:Season`, `seasons.py`)

`Recipe.seasons` : `printemps`, `ete`, `automne`, `hiver`, plusieurs possibles ; liste vide = toute l'année.
`Recipe.fits(season)` est vrai si la liste est vide ou contient la saison. `season_of(day)` suit les saisons
météorologiques (déc.–fév. hiver, mars–mai printemps, juin–août été, sept.–nov. automne).
L'ancien tag `saison` est retiré à la lecture (`RecipeContent._drop_legacy_tags`).

## Suggestions (`suggestions.py:rank_recipes`)

Score = ratio d'ingrédients dispo × 100 + 15 par ingrédient à finir vite − 50 si cuisiné depuis moins de
`RECENTLY_COOKED_DAYS` jours + 12 si le membre aime (+10 « rapide » quand le filtre rapide est actif)
+ 40 si la recette est du socle (`is_core_recipe` : aimée par un membre ou cuisinée ≥ `CORE_MIN_TIMES_COOKED`
fois en 30 jours, sinon raison « À découvrir ») + 10 si la recette est marquée pour la saison visée, − 30 si elle est marquée pour d'autres saisons
(saison visée = filtre `season`, sinon `season_of(today)` ; les recettes « toute l'année » sont neutres).
Le filtre `season` exclut les recettes qui ne lui correspondent pas.
Les desserts sont exclus sauf filtre `tag=dessert`. Constantes : `domain/constants.py`.

Correspondance recette ↔ stock (`availability.py:find_stock_item`) : nom normalisé identique, sinon `names.py:names_match`
(même premier mot, et tous les mots de l'ingrédient dans le nom du stock : « crème fraîche » → « crème fraîche épaisse »,
mais « tomates » ≠ « purée de tomates »). Le stock ne doit pas ajouter de complément (« bœuf » ≠ « bœuf à braiser »,
« noix » ≠ « noix de cajou ») ni de transformation (`_PROCESSED` : « oignons » ≠ « oignons frits », « raisins secs »).
Un achat dont le `stock_name` ne trouve rien crée un nouvel article.

## Contexte de courses (`shopping.py:build_shopping_context`)

| Clé | Contenu |
|---|---|
| `to_buy_drive` / `to_buy_fresh_market` / `to_buy_other` | Articles à racheter, séparés par circuit, avec `preferred_product` |
| `expiring_soon`, `in_stock` | Garde-manger |
| `upcoming_plan` | Repas prévus (`UPCOMING_PLAN_DAYS`) et ingrédients manquants |
| `to_buy_for_plan` | `build_plan_purchases` : besoins cumulés des repas prévus (ingrédients non optionnels, unités converties) moins le stock suivi en quantité ; `a_acheter` avec `to_buy_quantity`, ou `a_verifier` si unités incomparables (pièces / grammes). Les articles sans quantité (basiques…) sont ignorés : ils passent par `to_buy_*` |
| `core_recipes` / `discovery_candidates` | Socle (aimées ou souvent faites) / jamais aimées ni faites et que personne n'aime pas : base du menu de la semaine, 1 à 2 découvertes au plus |
| `skipped_planned_meals` | `skipped_planned_meals` : recettes prévues sur les 30 derniers jours (jusqu'à J-2) sans `mark_cooked` à ±1 jour → à moins reprévoir |
| `cooked_this_week`, `most_cooked_recently` | Ce que le foyer cuisine vraiment (semaine ISO en cours, 30 derniers jours) |
| `member_tastes` | Par membre : recettes qu'il aime, recettes qu'il n'aime pas |
| `preferred_products` | Produit le plus acheté par ingrédient (historique des courses) |
| `notes`, `guidance` | Mémoire du foyer + règles pour l'agent |
