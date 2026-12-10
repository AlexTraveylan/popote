# Fonctionnement et choix

Ce document décrit le comportement attendu de Popote et la raison des choix, pour pouvoir le faire évoluer sans
l'historique des conversations qui l'ont construit. Détail technique : [../back/docs/](../back/docs/index.md).

## Principes

- **Local et sans compte.** Un PC du foyer héberge tout. Les membres sont listés dans `back\.env`
  (`HOUSEHOLD_MEMBERS`) ; sur chaque appareil on choisit « qui je suis » une fois, le choix reste dans le navigateur.
- **Mobile d'abord.** Toute l'interface est pensée pour un téléphone, en français.
- **Le back-end porte les règles.** Le front n'affiche que ce que l'API calcule (disponibilité, classement, décomptes).
- **Claude fait les courses.** Le serveur MCP expose tout le contexte utile ; Claude prépare le panier du drive puis
  enregistre ce qui a été acheté, ce qui remet le stock à jour.
- **Données personnelles hors GitHub.** Le dépôt est public : noms, notes du foyer, historique d'achats et clé restent
  dans `back\.env` et `back\data\`.

## Écrans

| Onglet | Ce qu'on y fait |
|---|---|
| **On mange quoi ?** | Compteur « N recettes possibles avec ce qu'il y a à la maison » ; liste des recettes, filtre « J'ai tout » actif par défaut (seulement les recettes dont tous les ingrédients requis sont là) ; recherche « Contient… » (titre et ingrédients) ; Plats / Desserts ; filtres ♥ J'aime, Rapide ; la fiche permet de modifier ou retoucher la recette avant de dire « J'ai cuisiné ça » ; bouton « ✨ Rien ne tente ? Une autre idée avec ce qu'on a » (ChatGPT part du stock) |
| **Recettes** | Toutes les recettes, recherche, filtres (J'aime, J'aime pas, rapide, saisons, tags) ; création à la main ou avec ChatGPT en **mode exploration** (recette nouvelle pour enrichir le catalogue, sans regarder le stock) ; modifier, retoucher avec ChatGPT, supprimer |
| **Stock** | Recherche et « À racheter » sur tout le stock, familles en onglets, case « bientôt plus », quantités avec +/− (cuisine), dates limites ; « + Nouvel article » ; glisser un article vers la gauche pour le supprimer (annulable) |
| **Courses** | À racheter par circuit, mémoire du foyer (notes), historique des courses |

## Règles métier

### Stock

- Familles : **cuisine** (ingrédients des recettes), **basiques** (sel, huile, épices…), **petit-déj et goûters**,
  **fruits**, **maison** (papier toilette, pastilles lave-vaisselle, croquettes…).
- Circuits d'achat : **drive**, **marché**, **autre fournisseur**. Les fruits frais vont au marché par défaut : la
  qualité des fruits du drive n'est pas satisfaisante, Claude ne doit pas les commander au drive.
- **La famille décide du suivi** : tout ce qui est en **cuisine** se suit avec la quantité (et la date), sans case
  « bientôt plus » (à 0 ou sous le minimum, il part dans les courses), tout le reste juste avec « bientôt plus ». Un article sans quantité n'a rien à faire en cuisine : il est rangé dans les basiques
  (ex. herbes surgelées). Ajouter un article n'est pas un achat.
- Un aliment qui sert **dans une recette** va en cuisine, même s'il sert aussi au petit-déj (œufs, bacon, pain de
  mie) : un seul compteur, décompté par « J'ai cuisiné » et à la main (−) pour le petit-déj. Petit-déj et goûters ne
  garde que ce qui ne sert jamais en recette (céréales, compotes, biscuits).
- **Nouvel article** : le champ Nom propose les noms déjà connus (stock et recettes) ; « ✨ Remplir le reste avec
  ChatGPT » corrige le nom (reprend un nom connu si c'est le même produit, sans fusionner deux produits différents)
  et choisit famille, rayon, circuit et unité (placard et condiments comme sucre, farine ou miel → basiques, même
  s'ils servent en recette). On relit avant d'enregistrer.
- Les noms sont comparés sans casse, accents, pluriel ni petits mots (« Aubergines » = « aubergine ») ; une faute
  de frappe n'est pas rattrapée, d'où les suggestions et ChatGPT. Quand ChatGPT écrit une recette, il reprend les
  noms d'ingrédients déjà connus.
- **Minimum à garder** (cuisine, facultatif) : en dessous, l'article passe tout seul « à racheter » (« sous le
  minimum »), sans attendre qu'il soit épuisé. Utile pour ce qu'on mange aussi hors recettes.
- **Remplir jusqu'à** (cuisine, facultatif) : la quantité à avoir après les courses (ex. 30 œufs). Quand l'article
  est à racheter, la liste dit combien en acheter pour y revenir.
- Le **rayon** (fruits et légumes, crèmerie, surgelés…) ne sert qu'à ranger la liste de courses ; le formulaire ne
  propose que les rayons qui ont du sens pour la famille (aucun choix pour les fruits).
- La recherche du stock porte sur **toutes les familles** ; le filtre « À racheter » aussi.
- Suppression un par un seulement (glisser à gauche), jamais en masse : trop risqué.

### Cuisiner

- « J'ai cuisiné ça » enregistre le repas pour la personne connectée, aujourd'hui, et **ne décompte que la famille
  cuisine** (quantités converties g/kg, ml/cl/l). Les basiques et consommables se gèrent à la main avec « bientôt plus ».
- Un message permet d'annuler juste après (le stock est rendu).
- Le front n'affiche **pas de planning** : on choisit ce qu'on cuisine dans la liste du jour. Le planning sert à Claude
  pour les courses de la semaine (outils MCP `plan_meal`, `unplan_meal`, voir « Serveur MCP »).

### Goûts

- Sur une recette : **♥ J'aime** ou **👎 J'aime pas**, au nom de la personne connectée ; les deux s'excluent.
- Une recette que je n'aime pas n'apparaît plus dans **mes** idées du jour (elle reste pour les autres).
- **Quand tous les membres n'aiment pas une recette, elle est supprimée** (avec « Annuler » pour la remettre).
- Il n'y a pas de notion « sait la faire » : seuls j'aime et j'aime pas comptent (l'ancien champ `cooks` est ignoré).

### Suggestions du jour

Classement par l'API : part d'ingrédients disponibles, ingrédients à finir vite, pénalité si cuisinée ces 6 derniers
jours, bonus si le membre aime, bonus « rapide » quand le filtre est actif, bonus de saison et pénalité hors saison.
Les desserts n'apparaissent qu'avec « Desserts » (et seulement eux) : une recette sucrée doit avoir le tag dessert. Détail : [../back/docs/domain.md](../back/docs/domain.md).

### Saisons

Une recette a zéro, une ou plusieurs saisons (printemps, été, automne, hiver) ; aucune = toute l'année. Sans filtre,
les recettes de la saison en cours passent devant ; choisir une saison permet quand même une recette d'été en hiver.

## ChatGPT

- Génération via l'API OpenAI Responses (`responses.parse`) avec une sortie Pydantic stricte : la recette revient
  directement au bon format, l'utilisateur la relit dans le formulaire puis la garde ou en demande une autre.
- Le bouton « ✨ » envoie : les ingrédients disponibles (cuisine + basiques), ceux à finir vite, la saison, les goûts
  connus de chaque membre (« X aime… / n'aime pas… »), les notes du foyer, les titres existants (pour ne pas
  dupliquer) et, par défaut, la contrainte « seulement avec ce qu'il y a » (plus sel, poivre, huile, épices).
- Modèle : **`gpt-6.1-terra`** (choisi le 27/11/2026). Tarif standard 1 $ / million de tokens en entrée et 5 $ en
  sortie, soit environ 2 centimes par recette ; réponse en ~13 s. `gpt-5-mini` (l'ancien choix) est déprécié et
  répondait en ~36 s. `gpt-6-luna` serait 10 fois moins cher mais moins solide ; `gpt-6.2-sol` / `astra` coûtent
  2 à 8 fois plus sans besoin réel ici. Se change dans `OPENAI_MODEL`.

## Serveur MCP

Outils : contexte de courses complet, ingrédients disponibles, idées du jour (`suggest_recipes`), « j'ai cuisiné »
(`mark_cooked`), j'aime / j'aime pas (`set_recipe_preference`), recettes (filtres membre, tag, rapidité, saison),
ajout/modification de recette, enregistrement d'une course (réassort automatique), historique d'achats, mise à jour
d'un article, notes du foyer, historique des repas, planning. Parcours type et détails :
[../back/docs/mcp.md](../back/docs/mcp.md). Mode d'emploi et skills : [utiliser-avec-claude.md](utiliser-avec-claude.md).

Courses de la semaine : Claude prévoit les repas à la maison (`plan_meal`) d'après les goûts, ce qui est vraiment
cuisiné et le stock, puis le contexte donne `to_buy_for_plan` (quantités cumulées des recettes moins le stock). Il
apprend à chaque tour : le menu repose sur un socle de recettes aimées ou souvent cuisinées, avec 1 à 2
découvertes au plus (marquées « À découvrir » dans l'app, gardées si elles plaisent) ; recettes prévues mais jamais cuisinées
(`skipped_planned_meals`) écartées. D'où l'importance de `mark_cooked`.

Règles données à Claude : appeler `get_shopping_context` avant les courses ; pas de fruits frais au drive ; après la
commande, `record_shopping_trip` avec les produits réellement mis au panier (nom générique + libellé exact du magasin).
Claude ne valide ni ne paie jamais une commande lui-même : l'humain le fait.

## Évolutions passées (résumé)

| Version | Changement |
|---|---|
| 0.1 | Première version : stock, recettes par membre, j'ai cuisiné, suggestions, planning, courses, ChatGPT, MCP |
| 0.2 | Saisons des recettes ; suppression d'articles du stock (glisser), « + Nouvel article » à suivre |
| 0.3 | Onglet Semaine et planning retirés ; page « On mange quoi ? » centrée sur le faisable ; j'aime / j'aime pas avec suppression collective ; bouton ChatGPT avec le stock ; seule la famille cuisine est décomptée |
| monorepo | `popote-back` et `popote-front` réunis ; scripts d'installation, démarrage automatique, sauvegarde ; modèle `gpt-6.1-terra` |

Détail par version : [../back/CHANGELOG.md](../back/CHANGELOG.md) et [../front/CHANGELOG.md](../front/CHANGELOG.md).
