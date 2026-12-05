---
name: popote-courses
description: Préparer et faire les courses du foyer avec Popote (MCP) puis remplir le panier du drive. À utiliser quand l'utilisateur demande de faire les courses, préparer la liste, remplir le panier du drive, ou enregistrer des courses déjà faites dans Popote.
---

# Faire les courses avec Popote

Prérequis : le serveur MCP `popote` est branché (outils `mcp__popote__*`). S'il ne répond pas, dire à l'utilisateur
que Popote est arrêté ou injoignable (voir `docs/exploitation.md` du dépôt Popote) et s'arrêter.

## 1. Lire le contexte

Appeler `get_shopping_context`. Il donne :

- `to_buy_drive` : à racheter au drive, avec `preferred_product` (libellé déjà acheté par le passé); `reason` « sous le minimum » = article mangé aussi hors recettes (petit-déj…), en prendre assez pour repasser nettement au-dessus de `min_quantity` ; `to_buy_quantity` (si renseigné) = quantité exacte à acheter pour remplir le stock (`refill_quantity`) ;
- `to_buy_fresh_market` (fruits frais, marché) et `to_buy_other` (autre fournisseur) : **jamais au drive** ;
- `expiring_soon`, `in_stock`, `cooked_this_week`, `most_cooked_recently`, `member_tastes` (likes / dislikes),
  `notes` (préférences, budget, magasin habituel), `recent_trips`, `guidance`.

## 2. Prévoir la semaine (courses de la semaine, le cas par défaut)

Le planning est un outil interne pour calculer les courses : l'utilisateur ne le voit pas dans l'app et choisit
librement quoi cuisiner parmi les recettes faisables. Parler d'« idées de repas pour la semaine », pas de planning.

1. **Boucler la semaine passée** : demander ce qui a été cuisiné et pas encore noté (`mark_cooked`), et le verdict
   sur les découvertes de la semaine passée (`set_recipe_preference` : j'aime → elle rejoint le socle).
2. **Repas à couvrir** : les `notes` disent quels repas se prennent à la maison (ex. midis en semaine à la cantine).
   Si aucune note ne le dit, demander une fois et le mémoriser avec `add_household_note`.
3. **Choisir les recettes** :
   - l'essentiel dans `core_recipes` (aimées ou souvent faites), de préférence aimées par plusieurs membres ;
   - **1 à 2 découvertes au plus** dans `discovery_candidates`, signalées comme telles ; jamais pour le seul motif
     qu'elles collent au stock ;
   - le stock (viande, congelé, `expiring_soon`) sert à choisir **dans le socle** ;
   - rapides (≤ 30 min) les soirs de semaine, mijotés le week-end, de saison, pas deux fois la même recette ;
   - écarter `skipped_planned_meals` (prévues mais jamais faites) ; le gâteau du week-end si une note le demande.
4. Montrer les idées de repas (jour × midi/soir, découvertes marquées) et, après accord, `plan_meal` pour chacune
   (`unplan_meal` pour corriger).
5. Relire `get_shopping_context` : `to_buy_for_plan` donne les quantités à acheter pour ces repas
   (`a_verifier` = unités incomparables, estimer soi-même avec `in_stock`).
6. **Petit-déj et goûters** : ils ne sont pas suivis en quantité. Reprendre les produits qui reviennent à chaque
   course dans `preferred_products` / `get_purchase_history` (`times_bought`), en priorité ceux de `to_buy_*`.

## 3. Proposer la liste avant d'acheter

Construire une liste groupée par rayon :

1. tout `to_buy_drive`, avec le produit préféré quand il existe (`get_purchase_history` pour retrouver un libellé) ;
2. tout `to_buy_for_plan` (repas prévus), converti en produits du magasin (paquets) ;
3. le petit-déj et les goûters de la semaine ;
4. en respectant les `notes` du foyer (budget, interdits, habitudes).

Montrer la liste à l'utilisateur, avec un total estimé si possible, et **attendre son accord** avant de remplir le
panier. Lister à part, pour information, `to_buy_fresh_market` et `to_buy_other`.

## 4. Remplir le panier du drive

Dans le navigateur de l'utilisateur (le site du drive habituel, compte déjà connecté) :

- suivre l'ordre de choix des `notes` du foyer (produit habituel, favoris du site, promos, prix au kilo…) ; lire
  d'abord les pages de favoris et de promos du drive quand les notes en donnent l'adresse ;
- chercher chaque produit, préférer le libellé déjà acheté, prendre une alternative proche si indisponible et le dire ;
- avant d'ajouter ou de remplacer un produit, regarder s'il est déjà dans le panier (recherche sans tenir compte
  des majuscules) : un produit habituel déjà présent ne se remplace pas ;
- **ne jamais valider la commande, choisir un créneau payant, ni payer** : l'utilisateur le fait lui-même ;
- en cas de captcha ou de vérification anti-robot : s'arrêter et demander à l'utilisateur de la faire ;
- ne jamais saisir de mot de passe ni de données bancaires.

Terminer par un récapitulatif : produits ajoutés, remplacements, introuvables, total du panier. Une préférence
donnée en route (« plus jamais cette marque », « en bocal ») se mémorise tout de suite avec `add_household_note`.

## 5. Enregistrer les courses dans Popote

Quand l'utilisateur confirme que la commande est passée (ou pour des courses faites ailleurs), appeler
`record_shopping_trip` avec seulement ce qui a réellement été acheté. L'utilisateur modifie souvent le panier à la
main : relire le **détail de la commande** sur le site (« Mes commandes »), pas le panier préparé.

Historique manquant (premières courses, commandes passées sans Claude) : lire les anciennes commandes du site et les
enregistrer avec `update_stock=false` (route HTTP `POST /api/shopping/trips?update_stock=false`) pour apprendre les
produits habituels sans toucher au stock. Le `record_shopping_trip` du MCP, lui, remet toujours le stock à jour.

- `store` (nom du magasin), `channel` (`drive`, `marche` ou `autre`), `total` si connu ;
- pour chaque ligne : `product_name` = libellé exact du magasin, `stock_name` = nom générique de l'ingrédient tel
  qu'il apparaît dans le stock (« lardons », « papier toilette »), `kind`, `category`, `packs`, et si mesurable
  `pack_quantity` + `pack_unit` (g, kg, ml, cl, l, piece), `unit_price`, `expires_on` si connu.
  Si l'article du stock est compté en tranches ou en pièces (`get_shopping_context` → `in_stock`), donner
  `pack_quantity` dans cette unité : nombre de tranches ou de pièces du paquet, lu sur le libellé (« 14 tranches »)
  ou, à défaut, sur la fiche produit du drive. Popote lit aussi le libellé tout seul quand il le contient.
  `stock_name` reprend exactement le nom du stock existant ; un nom inconnu crée un nouvel article.

Le stock se remet à jour tout seul (quantités ajoutées, « bientôt plus » décoché). Relire ensuite le stock des
articles achetés : une quantité restée à 0 ou un mauvais regroupement se corrige avec `update_stock_item`. Si un
article se rachète toujours en même quantité (« 30 œufs »), le noter avec `update_stock_item(refill_quantity=…)`.
