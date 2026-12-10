from typing import Final, override

from openai import AsyncOpenAI, OpenAIError
from pydantic import BaseModel

from src.domain.entities import (
    RecipeContent,
    RecipeIngredient,
    RecipeTag,
    Season,
    ShoppingChannel,
    StockCategory,
    StockKind,
)
from src.domain.errors import RecipeGenerationError
from src.domain.ports import GenerationContext, RecipeGenerator, StockItemDraft
from src.domain.seasons import SEASON_LABELS

_INSTRUCTIONS: Final = """Tu es le cuisinier d'un foyer français (deux adultes, deux enfants de 6 et 8 ans) avec une touche péruvienne.
Tu proposes des recettes familiales réalistes, en français, avec les produits de la saison visée.
Règles de sortie :
- Noms d'ingrédients courts et génériques, au pluriel courant, sans marque (ex. « pommes de terre », « crème fraîche », « lardons »), pour qu'ils correspondent au stock du foyer.
- Unités parmi : g, kg, ml, cl, l, piece, c. à s., c. à c., tranche, gousse, botte, pincée. quantity = null si sans objet (sel, poivre).
- optional = true pour les ingrédients de finition ou facultatifs (sel, poivre, herbes).
- servings = 4 par défaut. prep_minutes = temps total réel (préparation + cuisson).
- steps : 3 à 8 étapes courtes et concrètes.
- tags : uniquement parmi la liste autorisée ; « rapide » seulement si prep_minutes <= 30.
- seasons : saisons où la recette a du sens (printemps, ete, automne, hiver), plusieurs possibles ; liste vide si elle se fait toute l'année.
- Ne propose pas un titre déjà existant dans le foyer.
- Quand un ingrédient figure dans la liste des ingrédients déjà connus du foyer, reprends exactement ce nom."""

_STOCK_INSTRUCTIONS: Final = """Tu ranges un nouvel article dans le stock d'un foyer français.
À partir du nom tapé (parfois avec une faute, une majuscule ou un espace en trop), renvoie :
- name : nom générique court en minuscules, sans marque. Si c'est le même produit qu'un nom de la liste des noms
  connus (faute, pluriel, variante d'écriture), reprends exactement ce nom. Sinon garde le produit tapé : deux
  produits différents restent différents (« steak haché » n'est pas « bœuf à braiser »).
- kind, dans cet ordre de priorité :
  1. basique : produit de placard ou condiment qu'on ne compte pas, même s'il sert en recette (sel, poivre, huile,
     vinaigre, épices, herbes, farine, sucre, miel, levure, bouillon, moutarde, sauce soja, ketchup…) ;
  2. fruit : fruits frais ; maison : entretien, hygiène, animaux ;
  3. ingredient : le reste de ce qui sert dans une recette, qu'on compte, même s'il sert aussi au petit-déjeuner
     (légumes, viandes, poissons, crèmerie, œufs, bacon, pain de mie, pâtes, riz…) ;
  4. petit_dej_gouter : ce qui ne sert jamais en recette (céréales, biscuits, compotes, confiture).
- category : le rayon du magasin.
- channel : marche pour les fruits frais, drive sinon (autre seulement si le foyer l'achète ailleurs).
- unit : pour kind=ingredient, l'unité de comptage naturelle (piece, g, kg, ml, cl, l, tranche, botte), sinon null."""


class _GeneratedIngredient(BaseModel):
    name: str
    quantity: float | None
    unit: str | None
    optional: bool


class _GeneratedRecipe(BaseModel):
    title: str
    summary: str
    servings: int
    prep_minutes: int
    ingredients: list[_GeneratedIngredient]
    steps: list[str]
    tags: list[RecipeTag]
    seasons: list[Season]


def _describe_context(context: GenerationContext) -> str:
    lines = [f"Membres du foyer : {', '.join(context.members)}."]
    if context.member:
        lines.append(f"La recette est pour {context.member}, qui la cuisinera.")
    if context.quick:
        lines.append("Contrainte : recette rapide, 30 minutes maximum tout compris.")
    lines.append(f"Saison visée : {SEASON_LABELS[context.season]}.")
    if context.available_ingredients:
        lines.append(f"Ingrédients disponibles à utiliser en priorité : {', '.join(context.available_ingredients)}.")
    if context.expiring_ingredients:
        lines.append(f"À utiliser d'urgence (bientôt périmés) : {', '.join(context.expiring_ingredients)}.")
    if context.explore:
        lines.append(
            "Mode exploration : on enrichit le catalogue du foyer. Ignore ce qu'il y a dans les placards, "
            "propose une recette nouvelle qui change des recettes connues (autre cuisine, autre technique, "
            "légume oublié…), tout en restant faisable un soir de semaine ou un week-end."
        )
    if context.stock_only:
        lines.append(
            "Contrainte forte : n'utilise que les ingrédients disponibles listés, "
            "plus sel, poivre, huile et épices courantes. Rien d'autre à acheter."
        )
    if context.member_tastes:
        lines.append("Goûts connus (à respecter, sans refaire ces recettes) :")
        lines.extend(f"- {taste}" for taste in context.member_tastes)
    if context.household_notes:
        lines.append("Préférences du foyer :")
        lines.extend(f"- {note}" for note in context.household_notes)
    if context.existing_titles:
        lines.append(f"Recettes déjà connues (ne pas dupliquer) : {', '.join(context.existing_titles)}.")
    if context.known_ingredients:
        lines.append(_describe_known(context.known_ingredients))
    lines.append(f"Tags autorisés : {', '.join(tag.value for tag in RecipeTag)}.")
    return "\n".join(lines)


def _describe_recipe(recipe: RecipeContent) -> str:
    return recipe.model_dump_json(indent=2)


def _to_content(generated: _GeneratedRecipe) -> RecipeContent:
    return RecipeContent(
        title=generated.title,
        summary=generated.summary,
        servings=generated.servings,
        prep_minutes=generated.prep_minutes,
        ingredients=[
            RecipeIngredient(
                name=ingredient.name,
                quantity=ingredient.quantity,
                unit=ingredient.unit,
                optional=ingredient.optional,
            )
            for ingredient in generated.ingredients
        ],
        steps=generated.steps,
        tags=list(dict.fromkeys(generated.tags)),
        seasons=generated.seasons,
    )


def _describe_known(names: list[str]) -> str:
    return f"Ingrédients déjà connus du foyer : {', '.join(names)}." if names else ""


class _GeneratedStockItem(BaseModel):
    name: str
    kind: StockKind
    category: StockCategory
    channel: ShoppingChannel
    unit: str | None


class OpenAIRecipeGenerator(RecipeGenerator):
    def __init__(self, api_key: str, model: str) -> None:
        self._client = AsyncOpenAI(api_key=api_key)
        self._model = model

    async def _parse(self, prompt: str) -> RecipeContent:
        try:
            response = await self._client.responses.parse(
                model=self._model,
                instructions=_INSTRUCTIONS,
                input=prompt,
                text_format=_GeneratedRecipe,
            )
        except OpenAIError as error:
            raise RecipeGenerationError(f"OpenAI a refusé la demande : {error}") from error
        parsed = response.output_parsed
        if parsed is None:
            raise RecipeGenerationError("OpenAI n'a pas renvoyé de recette exploitable")
        return _to_content(parsed)

    @override
    async def create(self, request: str, context: GenerationContext) -> RecipeContent:
        prompt = f"{_describe_context(context)}\n\nDemande : {request}"
        return await self._parse(prompt)

    @override
    async def rework(
        self,
        recipe: RecipeContent,
        instruction: str,
        context: GenerationContext,
    ) -> RecipeContent:
        prompt = (
            f"{_describe_context(context)}\n\nRecette actuelle :\n{_describe_recipe(recipe)}\n\n"
            f"Modifie cette recette selon la consigne suivante, en gardant tout le reste : {instruction}\n"
            "Tu peux garder le même titre s'il reste juste."
        )
        return await self._parse(prompt)

    @override
    async def describe_stock_item(self, name: str, known_ingredients: list[str]) -> StockItemDraft:
        try:
            response = await self._client.responses.parse(
                model=self._model,
                instructions=_STOCK_INSTRUCTIONS,
                input=f"{_describe_known(known_ingredients)}\n\nNom tapé : {name}",
                text_format=_GeneratedStockItem,
            )
        except OpenAIError as error:
            raise RecipeGenerationError(f"OpenAI a refusé la demande : {error}") from error
        parsed = response.output_parsed
        if parsed is None:
            raise RecipeGenerationError("OpenAI n'a pas renvoyé d'article exploitable")
        return StockItemDraft.model_validate(parsed.model_dump())
