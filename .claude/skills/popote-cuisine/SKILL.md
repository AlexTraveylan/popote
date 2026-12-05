---
name: popote-cuisine
description: Répondre à « on mange quoi ? » avec Popote (MCP), noter qu'un plat a été cuisiné, enregistrer j'aime / j'aime pas, ou mettre à jour le stock à la voix. À utiliser pour toute question sur ce qu'on peut cuisiner avec ce qu'il y a à la maison, ou pour dire « j'ai fait telle recette », « on n'aime pas ça », « il n'y a plus de sel ».
---

# Cuisiner au quotidien avec Popote

Prérequis : le serveur MCP `popote` est branché (outils `mcp__popote__*`). Les membres du foyer sont ceux que
renvoie `get_shopping_context` (`members`) ; demander « qui es-tu ? » si ce n'est pas clair, sans deviner.

## On mange quoi ?

1. `suggest_recipes(member=<membre>, cookable_only=true)` : recettes faisables tout de suite, déjà classées
   (à finir vite, variété, saison, goûts). Options : `quick_only`, `liked_only`, `tag` (poisson, vegetarien,
   peruvien, mijote, dessert…), `season` (printemps, ete, automne, hiver).
2. Rien de faisable : relancer avec `cookable_only=false` et présenter les recettes avec ce qui manque (`missing`).
3. Présenter 3 à 5 idées : titre, temps, pourquoi (raisons), ce qui manque éventuellement.
4. Pour le détail d'une recette : `get_recipe(recipe_id)`.

## J'ai cuisiné ça

`mark_cooked(recipe_id, member)` (`servings` si différent de la recette). Seuls les ingrédients de la famille
« cuisine » sont décomptés ; les basiques (sel, huile, épices…) se gèrent avec « bientôt plus ». Résumer à
l'utilisateur ce qui a été retiré du stock (`consumed`) et ce qui n'a pas pu l'être (`not_counted`, `missing`).

## J'aime / j'aime pas

`set_recipe_preference(recipe_id, member, likes=true)` ou `dislikes=true` (les deux s'excluent ; `false` retire le
choix). Si la réponse contient `deleted=true`, prévenir : tous les membres n'aimaient pas la recette, elle a été
supprimée ; on peut la recréer avec `add_recipe` à partir de `recipe` si c'était une erreur.

## Stock

- « Il n'y a plus de X » / « bientôt plus de X » : `update_stock_item(name, running_low=true)` ; pour un article de
  cuisine (avec quantité), `running_low` est ignoré : mettre `quantity=0` (ou la quantité restante).
- « J'ai racheté X » sans passer par les courses : `update_stock_item(name, quantity=..., unit=..., running_low=false)`.
- Nouvel article ou mauvais rayon : `update_stock_item(name, category=..., kind=..., channel=...)` (sans
  `category`, un nouvel article va dans `autre`). La famille décide du suivi : seul `kind=ingredient` (cuisine) garde
  une quantité ; un article créé sans quantité est rangé en `basique`, et une quantité donnée à une autre famille est
  ignorée.
- Un aliment qui sert en recette va en cuisine même s'il sert aussi au petit-déj (œufs, bacon, pain de mie).
  « J'ai mangé 2 œufs » : baisser la quantité avec `update_stock_item(name, quantity=<reste>)`.
- « Il faut toujours avoir au moins 6 œufs » : `update_stock_item(name, min_quantity=6)` (même unité que la quantité).
- « Pour remplir le stock d'œufs, il en faut 30 » : `update_stock_item(name, refill_quantity=30)`.
- Ce qu'il y a à la maison : `list_available_ingredients`.

Ne jamais inventer un article ou une recette : chercher d'abord (`list_recipes`, `list_available_ingredients`).
