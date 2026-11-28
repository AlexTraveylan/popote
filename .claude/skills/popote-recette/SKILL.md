---
name: popote-recette
description: Ajouter ou modifier une recette dans Popote (MCP) à partir d'une discussion, d'une recette collée, d'une photo ou d'un lien. À utiliser quand l'utilisateur dit « ajoute cette recette », « garde cette recette dans Popote », « corrige la recette X ».
---

# Ajouter ou modifier une recette dans Popote

Prérequis : le serveur MCP `popote` est branché (outils `mcp__popote__*`).

## Avant d'ajouter

1. `list_recipes` : vérifier qu'une recette proche n'existe pas déjà (sinon proposer de la modifier).
2. `list_available_ingredients` : reprendre les noms tels qu'ils sont dans le stock, pour que la disponibilité et le
   décompte fonctionnent (« pommes de terre », « crème fraîche », « lardons », « œufs »).

## Format attendu (`add_recipe(recipe, fans?)`)

| Champ | Règle |
|---|---|
| `title` | Court, sans marque |
| `summary` | Une phrase |
| `servings` | 4 par défaut |
| `prep_minutes` | Temps total réel (préparation + cuisson) |
| `ingredients` | `name` générique au pluriel courant ; `quantity` + `unit` parmi g, kg, ml, cl, l, piece, c. à s., c. à c., tranche, gousse, botte, pincée ; `quantity: null` pour sel/poivre ; `optional: true` pour la finition |
| `steps` | 3 à 8 étapes courtes |
| `tags` | Parmi : rapide (≤ 30 min), vegetarien, poisson, peruvien, mijote, leger, a_congeler, invites, enfants, dessert, petit_dej |
| `seasons` | printemps, ete, automne, hiver (plusieurs possibles) ; vide = toute l'année |
| `fans` | Membres qui ont dit aimer ; sinon vide |

Montrer la recette mise en forme à l'utilisateur et l'ajouter après son accord. La source est enregistrée
automatiquement comme « claude ».

## Modifier

`get_recipe(recipe_id)` puis `update_recipe(recipe_id, recipe)` avec le contenu complet (le remplacement est total :
reprendre tous les champs, pas seulement ceux qui changent).
