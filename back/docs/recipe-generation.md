# Génération de recettes (ChatGPT)

Port `src/domain/ports/_recipe_generator.py:RecipeGenerator` (`create`, `rework`, `describe_stock_item`), contexte `GenerationContext`
construit par `use_cases/recipe_studio.py:RecipeStudio` : membres, membre demandeur, contrainte rapide,
saison visée (`season` de la demande, sinon `season_of(today)`), goûts de chaque membre (`member_tastes`),
contrainte `stock_only` (rien à acheter), demande vide remplacée par `DEFAULT_RECIPE_REQUEST`,
ingrédients dispo (familles cuisine + basiques), ingrédients à finir vite, notes du foyer, titres existants.
`use_stock=false` → `explore=true` : ni stock ni ingrédients à finir dans le contexte, consigne « exploration »
(recette nouvelle pour enrichir le catalogue). C'est le mode de l'onglet Recettes ; l'onglet Aujourd'hui garde
`use_stock=true` (idée avec ce qu'on a, `stock_only` possible).

**Vocabulaire stable** : `known_ingredients` (`recipe_studio.py:_known_ingredients`) = noms du stock (hors famille
maison) et des ingrédients des recettes, dédoublonnés par `normalize_name`. La consigne demande de reprendre
exactement un nom connu quand c'est le même produit, pour que recettes et stock se correspondent.

**Nouvel article du stock** : `RecipeStudio.draft_stock_item(name)` → `describe_stock_item(name, known_ingredients)`
renvoie un `StockItemDraft` (`name` corrigé ou repris d'un nom connu, `kind`, `category`, `channel`, `unit`) ;
consigne `_STOCK_INSTRUCTIONS` (un aliment qui sert en recette = `ingredient`, deux produits différents restent
différents). Rien n'est enregistré : le front pré-remplit le formulaire.

Adapter `src/adapters/driven/recipe_generators/_openai.py:OpenAIRecipeGenerator` :
`AsyncOpenAI().responses.parse(model=OPENAI_MODEL, instructions=..., input=..., text_format=_GeneratedRecipe)`
→ `response.output_parsed` est une instance Pydantic validée (sortie structurée stricte : tous les champs
requis, `tags` limité à l'enum `RecipeTag`, `seasons` à l'enum `Season`). `None` ou `OpenAIError` → `RecipeGenerationError` (HTTP 502).

Les brouillons ne sont jamais enregistrés : le front les affiche dans le formulaire, l'utilisateur corrige puis
enregistre (`POST /api/recipes` avec `source=chatgpt`, ou `PUT /api/recipes/{id}` pour une retouche).

Sans `OPENAI_API_KEY` : `UnavailableRecipeGenerator` (HTTP 503), `recipe_generation_enabled=false` côté front.
