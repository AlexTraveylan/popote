# Changelog

## 0.12.0 — 2026-12-10

- Stock : l'unité se choisit dans une liste (pièce, g, kg, ml, cl, l, tranche) ; pièce par défaut.

## 0.11.1 — 2026-12-10

- Aide de la famille Basiques : « même s'il sert en recette » (farine, sucre, miel…).

## 0.11.0 — 2026-12-10

- Stock, nouvel article : « ✨ Remplir le reste avec ChatGPT » à partir du nom ; le champ Nom propose les noms déjà
  connus (stock et ingrédients des recettes).

## 0.10.0 — 2026-12-10

- Aujourd'hui : recherche « Contient… » (titre et ingrédients), choix Plats / Desserts ; les tags (poisson,
  végétarien…) et les saisons disparaissent de cet écran (la saison reste prise en compte dans le classement).
- Fiche recette : Modifier, Retoucher avec ChatGPT et Supprimer depuis tous les écrans (plus besoin de passer par
  Recettes pour ajuster une recette avant de la cuisiner).

## 0.9.0 — 2026-12-05

- Stock : champ « Remplir jusqu'à » (cuisine) ; la liste de courses affiche la quantité à acheter.

## 0.8.1 — 2026-12-01

- Stock : un article de cuisine tient sur une ligne (nom à gauche, quantité à droite).

## 0.8.0 — 2026-12-01

- Stock : plus de case « bientôt plus » sur les articles de cuisine (la quantité et le minimum suffisent).

## 0.7.0 — 2026-11-30

- Service worker (`public/sw.js`, HTTPS seulement) : l'app (pas l'API) est servie depuis l'appareil puis mise à
  jour en arrière-plan ; une nouvelle version s'affiche à l'ouverture suivante.
- `vite preview` accepte les noms `.ts.net` (accès HTTPS par Tailscale).

## 0.6.0 — 2026-11-30

- Stock : « Minimum à garder » dans la fiche d'un article de cuisine, badge « sous le minimum ».
- Familles : aide « tout ce qui sert dans une recette va en cuisine, même s'il sert au petit-déj » ; rayon
  Charcuterie proposé en Petit-déj et goûters.

## 0.5.0 — 2026-11-29

- Formulaire de recette : la case « sait la faire » disparaît ; « Pour qui ? » devient « Qui l'aime ? » (une puce ♥
  par membre).

## 0.4.0 — 2026-11-29

- Stock : la famille décide du suivi (cuisine = quantité et date, le reste = « bientôt plus ») ; le choix « Comment
  le suivre ? » disparaît. Le rayon ne propose que ceux de la famille (aucun pour les fruits).
- Stock : la recherche et « À racheter » portent sur toutes les familles (résultats groupés par famille).
- Recettes : « Avec ChatGPT » devient un mode exploration (recette nouvelle, sans regarder le stock). Aujourd'hui garde
  « Rien ne tente ? Une autre idée avec ce qu'on a ».
- Barre du bas : les 4 onglets occupent toute la largeur (il y avait 5 colonnes).
- Les dernières données sont gardées sur l'appareil (7 jours) : l'app s'affiche tout de suite quand iOS la recharge,
  puis se met à jour en arrière-plan.

## 0.3.3 — 2026-11-28

- Réseau lent ou instable (accès à distance) : une erreur passagère ne remplace plus l'app par « Popote est
  injoignable » ni n'affiche de bandeau quand des données sont déjà là (`blockingError`) ; 3 nouvelles tentatives au
  lieu d'une ; les suggestions et la vue courses gardent l'ancien résultat pendant le rechargement (plus de liste vide).
- Écran d'accueil iPhone / Android : `manifest.webmanifest` (plein écran), icônes PNG (`apple-touch-icon`, 192, 512,
  maskable).

## 0.3.2 — 2026-11-28

- Stock, nouvel article : changer la famille n'écrase plus le rayon choisi à la main (il ne suit la famille que s'il
  est encore sur sa valeur par défaut).

## 0.3.1 — 2026-11-28

- Intégré au monorepo `popote` (dossier `front/`) ; servi en production par `vite preview` (scripts de la racine).

## 0.3.0 — 2026-11-27

- Onglet Semaine et planning retirés ; Aujourd'hui n'a plus de navigation par jour.
- Aujourd'hui : compteur des recettes possibles avec le stock, filtre « J'ai tout » (actif par défaut), filtre « J'aime ».
- Bouton « ✨ Une idée de ChatGPT avec ce qu'on a » : envie facultative, saison, seulement avec le stock.
- Fiche recette : « J'ai cuisiné ça aujourd'hui » en un geste (annulable), « J'aime » / « J'aime pas » ;
  Modifier, Retoucher et Supprimer seulement depuis l'onglet Recettes.
- Recettes : filtres J'aime / J'aime pas ; « sait la faire » retiré de l'interface.

## 0.2.1 — 2026-11-21

- Stock : « + Nouvel article » pour suivre un nouvel article sans l'acheter, au choix juste avec « bientôt plus »
  (comme le sel) ou avec la quantité.
- Stock : suppression un par un en glissant l'article vers la gauche, annulable ; plus de « Tout supprimer ».

## 0.2.0 — 2026-11-21

- Recettes : saisons (🌱 ☀️ 🍂 ❄️) dans le formulaire, la fiche et les cartes ; filtre par saison.
- Aujourd'hui : filtre par saison, les recettes de la saison en cours passent devant.
- Nouvelle recette ChatGPT : choix de la saison visée.

## 0.1.0 — 2026-11-21

- Première version : écrans Aujourd'hui (suggestions selon le frigo, à finir vite, repas prévus), Recettes
  (filtres par membre et tags, fiche avec disponibilité, j'aime / je sais la faire, modification, retouche ChatGPT),
  nouvelle recette à la main ou avec ChatGPT, Stock (5 familles, quantités, dates, « bientôt plus »),
  Semaine (repas cuisinés avec annulation, planning 7 jours), Courses (à racheter par circuit, mémoire du foyer,
  historique), choix du membre gardé dans le navigateur.
