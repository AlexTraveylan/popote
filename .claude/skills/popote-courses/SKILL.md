---
name: popote-courses
description: Préparer et faire les courses du foyer avec Popote (MCP) puis remplir le panier du drive. À utiliser quand l'utilisateur demande de faire les courses, préparer la liste, remplir le panier du drive, ou enregistrer des courses déjà faites dans Popote.
---

# Faire les courses avec Popote

Prérequis : le serveur MCP `popote` est branché (outils `mcp__popote__*`). S'il ne répond pas, dire à l'utilisateur
que Popote est arrêté ou injoignable (voir `docs/exploitation.md` du dépôt Popote) et s'arrêter.

## 1. Lire le contexte

Appeler `get_shopping_context`. Il donne :

- `to_buy_drive` : à racheter au drive, avec `preferred_product` (libellé déjà acheté par le passé); `reason` « sous le minimum » = article mangé aussi hors recettes (petit-déj…), en prendre assez pour repasser nettement au-dessus de `min_quantity` ;
- `to_buy_fresh_market` (fruits frais, marché) et `to_buy_other` (autre fournisseur) : **jamais au drive** ;
- `expiring_soon`, `in_stock`, `cooked_this_week`, `most_cooked_recently`, `member_tastes` (likes / dislikes),
  `notes` (préférences, budget, magasin habituel), `recent_trips`, `guidance`.

## 2. Proposer la liste avant d'acheter

Construire une liste groupée par rayon :

1. tout `to_buy_drive`, avec le produit préféré quand il existe (`get_purchase_history` pour retrouver un libellé) ;
2. de quoi cuisiner quelques recettes appréciées : `suggest_recipes(cookable_only=false, liked_only=true)` et leurs
   `missing` ; éviter ce que les membres n'aiment pas ;
3. en respectant les `notes` du foyer (budget, interdits, habitudes).

Montrer la liste à l'utilisateur, avec un total estimé si possible, et **attendre son accord** avant de remplir le
panier. Lister à part, pour information, `to_buy_fresh_market` et `to_buy_other`.

## 3. Remplir le panier du drive

Dans le navigateur de l'utilisateur (le site du drive habituel, compte déjà connecté) :

- chercher chaque produit, préférer le libellé déjà acheté, prendre une alternative proche si indisponible et le dire ;
- **ne jamais valider la commande, choisir un créneau payant, ni payer** : l'utilisateur le fait lui-même ;
- en cas de captcha ou de vérification anti-robot : s'arrêter et demander à l'utilisateur de la faire ;
- ne jamais saisir de mot de passe ni de données bancaires.

Terminer par un récapitulatif : produits ajoutés, remplacements, introuvables, total du panier.

## 4. Enregistrer les courses dans Popote

Quand l'utilisateur confirme que la commande est passée (ou pour des courses faites ailleurs), appeler
`record_shopping_trip` avec seulement ce qui a réellement été acheté :

- `store` (nom du magasin), `channel` (`drive`, `marche` ou `autre`), `total` si connu ;
- pour chaque ligne : `product_name` = libellé exact du magasin, `stock_name` = nom générique de l'ingrédient tel
  qu'il apparaît dans le stock (« lardons », « papier toilette »), `kind`, `category`, `packs`, et si mesurable
  `pack_quantity` + `pack_unit` (g, kg, ml, cl, l, piece), `unit_price`, `expires_on` si connu.

Le stock se remet à jour tout seul (quantités ajoutées, « bientôt plus » décoché). Une nouvelle préférence apprise en
route (« plus de cette marque ») se mémorise avec `add_household_note`.
