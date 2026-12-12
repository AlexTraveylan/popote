from collections.abc import Callable
from datetime import date, timedelta
from typing import Final
from uuid import UUID

from mcp.server.mcpserver import MCPServer
from pydantic import BaseModel

from src.container import Container
from src.domain.constants import SUGGESTION_POOL_LIMIT
from src.domain.entities import (
    CookLog,
    HouseholdNote,
    MealSlot,
    PlannedMeal,
    PurchasedItem,
    Recipe,
    RecipeContent,
    RecipeSource,
    RecipeTag,
    Season,
    ShoppingChannel,
    ShoppingTrip,
    StockCategory,
    StockItem,
    StockKind,
)
from src.domain.shopping import PantryOverview, ShoppingContext
from src.domain.suggestions import Suggestion, SuggestionCriteria
from src.use_cases.recipe_service import PreferenceOutcome
from src.use_cases.shopping_service import PurchaseRecord
from src.use_cases.stock_service import NewStockItem, StockItemPatch

INSTRUCTIONS: Final = """Popote gère la cuisine d'un foyer : stock, recettes, repas cuisinés et historique des courses.
Avant de faire les courses : appelle get_shopping_context. Il contient ce qui manque (to_buy_drive, to_buy_fresh_market,
to_buy_other), les produits bientôt périmés, les repas prévus et leurs ingrédients manquants, ce que le foyer a vraiment
cuisiné cette semaine et ces 30 derniers jours, les goûts de chacun, les notes du foyer et les produits préférés déjà achetés.
Règles : les fruits frais (to_buy_fresh_market) ne s'achètent pas au drive ; to_buy_other vient d'un autre fournisseur.
Après la commande : appelle record_shopping_trip avec les produits réellement mis au panier (stock_name = nom générique
de l'ingrédient, product_name = libellé exact du magasin). Le stock se met à jour tout seul.
Ne valide jamais une commande et ne paie jamais : l'utilisateur le fait lui-même.
Pour savoir quoi cuisiner : suggest_recipes (cookable = tous les ingrédients requis sont à la maison).
Quand quelqu'un a cuisiné une recette : mark_cooked (décompte les ingrédients de la famille cuisine).
Goûts : set_recipe_preference (j'aime / j'aime pas) ; une recette que tous les membres n'aiment pas est supprimée.
Quand une recette est discutée avec l'utilisateur, ajoute-la avec add_recipe (noms d'ingrédients génériques)."""


class RecipeOverview(BaseModel):
    id: UUID
    title: str
    prep_minutes: int
    is_quick: bool
    tags: list[RecipeTag]
    seasons: list[Season]
    fans: list[str]
    dislikes: list[str]
    ingredients: list[str]


class SuggestionOverview(BaseModel):
    recipe_id: UUID
    title: str
    prep_minutes: int
    cookable: bool
    missing: list[str]
    reasons: list[str]


class TripRecorded(BaseModel):
    trip_id: UUID
    items_count: int
    total: float | None


def _overview(recipe: Recipe) -> RecipeOverview:
    return RecipeOverview(
        id=recipe.id,
        title=recipe.title,
        prep_minutes=recipe.prep_minutes,
        is_quick=recipe.is_quick,
        tags=recipe.tags,
        seasons=recipe.seasons,
        fans=recipe.fans,
        dislikes=recipe.dislikes,
        ingredients=[ingredient.name for ingredient in recipe.ingredients],
    )


def _suggestion_overview(suggestion: Suggestion) -> SuggestionOverview:
    return SuggestionOverview(
        recipe_id=suggestion.recipe.id,
        title=suggestion.recipe.title,
        prep_minutes=suggestion.recipe.prep_minutes,
        cookable=suggestion.availability.cookable,
        missing=suggestion.availability.missing,
        reasons=suggestion.reasons,
    )


def _today() -> date:
    return date.today()  # noqa: DTZ011


def build_mcp_server(container_provider: Callable[[], Container]) -> MCPServer:
    server = MCPServer(name="popote", title="Popote", instructions=INSTRUCTIONS)

    @server.tool(
        description="Tout le contexte pour préparer les courses : manques, stock, périmés, repas prévus, habitudes et produits préférés."
    )
    async def get_shopping_context() -> ShoppingContext:
        return await container_provider().shopping_service.context(_today())

    @server.tool(
        description="Ingrédients encore disponibles et articles à racheter, séparés par circuit d'achat (drive, marché, autre)."
    )
    async def list_available_ingredients() -> PantryOverview:
        return await container_provider().stock_service.overview(_today())

    @server.tool(
        description=(
            "Liste les recettes du foyer, filtrables par membre (qui la fait ou l'aime), tag, rapidité et saison. "
            "seasons vide = recette de toute l'année ; le filtre season garde aussi ces recettes-là."
        )
    )
    async def list_recipes(
        member: str | None = None,
        tag: RecipeTag | None = None,
        quick_only: bool = False,
        season: Season | None = None,
    ) -> list[RecipeOverview]:
        recipes = await container_provider().recipe_service.list_recipes(member, tag, quick_only, season)
        return [_overview(recipe) for recipe in recipes]

    @server.tool(
        description=(
            "Idées de recettes pour aujourd'hui, classées (stock, à finir vite, variété, saison, goûts du membre). "
            "cookable_only=true garde celles dont tous les ingrédients requis sont à la maison. "
            "Les recettes que le membre n'aime pas sont exclues ; les desserts seulement avec tag=dessert."
        )
    )
    async def suggest_recipes(
        member: str | None = None,
        cookable_only: bool = True,
        quick_only: bool = False,
        liked_only: bool = False,
        tag: RecipeTag | None = None,
        season: Season | None = None,
        limit: int = 10,
    ) -> list[SuggestionOverview]:
        criteria = SuggestionCriteria(
            today=_today(),
            member=member,
            quick_only=quick_only,
            only_liked=liked_only,
            tag=tag,
            season=season,
            limit=SUGGESTION_POOL_LIMIT,
        )
        suggestions = await container_provider().suggestion_service.suggest(criteria)
        kept = [suggestion for suggestion in suggestions if suggestion.availability.cookable or not cookable_only]
        return [_suggestion_overview(suggestion) for suggestion in kept[:limit]]

    @server.tool(
        description=(
            "« J'ai cuisiné ça » : enregistre le repas pour ce membre et décompte du stock les ingrédients de la "
            "famille cuisine (pas les basiques). servings vide = portions de la recette."
        )
    )
    async def mark_cooked(
        recipe_id: UUID,
        member: str,
        servings: int | None = None,
        cooked_on: date | None = None,
    ) -> CookLog:
        return await container_provider().cooking_service.cook(recipe_id, member, servings, cooked_on or _today())

    @server.tool(
        description=(
            "J'aime / j'aime pas d'un membre sur une recette (exclusifs). Si tous les membres n'aiment pas, "
            "la recette est supprimée (deleted=true)."
        )
    )
    async def set_recipe_preference(
        recipe_id: UUID,
        member: str,
        likes: bool | None = None,
        dislikes: bool | None = None,
    ) -> PreferenceOutcome:
        return await container_provider().recipe_service.set_preference(recipe_id, member, likes, dislikes)

    @server.tool(description="Recette complète : ingrédients avec quantités, étapes, tags, membres.")
    async def get_recipe(recipe_id: UUID) -> Recipe:
        return await container_provider().recipe_service.get(recipe_id)

    @server.tool(
        description=(
            "Ajoute une recette discutée avec l'utilisateur (noms d'ingrédients génériques, seasons vide = toute "
            "l'année). fans = membres qui l'aiment (peut rester vide)."
        )
    )
    async def add_recipe(recipe: RecipeContent, fans: list[str] | None = None) -> Recipe:
        return await container_provider().recipe_service.create(recipe, fans or [], RecipeSource.CLAUDE)

    @server.tool(description="Remplace le contenu d'une recette existante (titre, ingrédients, étapes, tags).")
    async def update_recipe(recipe_id: UUID, recipe: RecipeContent) -> Recipe:
        return await container_provider().recipe_service.replace_content(recipe_id, recipe)

    @server.tool(
        description=(
            "Enregistre des courses : historique des produits achetés et remise à jour automatique du stock. "
            "Pour un article du stock compté en tranches ou en pièces, pack_quantity + pack_unit dans cette unité "
            "(nombre de tranches du paquet, lu sur le libellé ou la fiche produit)."
        )
    )
    async def record_shopping_trip(
        store: str,
        items: list[PurchasedItem],
        shopped_on: date | None = None,
        channel: ShoppingChannel = ShoppingChannel.DRIVE,
        total: float | None = None,
        notes: str = "",
    ) -> TripRecorded:
        trip = ShoppingTrip(
            store=store,
            channel=channel,
            shopped_on=shopped_on or _today(),
            items=items,
            total=total,
            notes=notes,
        )
        saved = await container_provider().shopping_service.record_trip(trip)
        return TripRecorded(trip_id=saved.id, items_count=len(saved.items), total=saved.computed_total)

    @server.tool(
        description="Produits achetés lors des courses précédentes, filtrables par ingrédient ou libellé (ex. « pain de mie »)."
    )
    async def get_purchase_history(query: str | None = None, limit: int = 50) -> list[PurchaseRecord]:
        return await container_provider().shopping_service.purchase_history(query, limit)

    @server.tool(
        description=(
            "Met à jour un article du stock par son nom, ou le crée s'il n'existe pas. "
            "kind, category et channel vides : inchangés pour un article existant, valeurs par défaut "
            "(autre, circuit déduit de kind) pour un nouvel article. La famille décide du suivi : seul "
            "kind=ingredient (Cuisine) garde quantité, unité et date ; un ingrédient sans quantité est rangé "
            "en basique, et les autres familles ne suivent que running_low (ignoré en cuisine : « il n'y a plus de X » "
            "= quantity=0). min_quantity (même unité que la "
            "quantité, Cuisine seulement) : stock minimum à garder, en dessous l'article passe à racheter "
            "(ex. œufs mangés aussi au petit-déj ; 0 = racheter dès qu'épuisé). Sans min_quantity, un "
            "ingrédient épuisé n'est racheté que pour un repas prévu (to_buy_for_plan). refill_quantity (même unité, Cuisine seulement) : quantité à avoir "
            "après les courses ; to_buy_drive donne alors to_buy_quantity = refill_quantity - quantity (ex. œufs : 30)."
        )
    )
    async def update_stock_item(
        name: str,
        quantity: float | None = None,
        unit: str | None = None,
        running_low: bool | None = None,
        expires_on: date | None = None,
        kind: StockKind | None = None,
        category: StockCategory | None = None,
        channel: ShoppingChannel | None = None,
        min_quantity: float | None = None,
        refill_quantity: float | None = None,
    ) -> StockItem:
        service = container_provider().stock_service
        existing = await service.find_by_name(name)
        if existing is None:
            return await service.add(
                NewStockItem(
                    name=name,
                    kind=kind or StockKind.INGREDIENT,
                    category=category or StockCategory.AUTRE,
                    channel=channel,
                    quantity=quantity,
                    unit=unit,
                    expires_on=expires_on,
                    running_low=running_low or False,
                    min_quantity=min_quantity,
                    refill_quantity=refill_quantity,
                ),
            )
        patch = StockItemPatch(
            kind=kind,
            category=category,
            channel=channel,
            quantity=quantity,
            unit=unit,
            running_low=running_low,
            expires_on=expires_on,
            min_quantity=min_quantity,
            refill_quantity=refill_quantity,
        )
        return await service.update(existing.id, patch)

    @server.tool(description="Mémorise une préférence ou une habitude du foyer (ex. « pas de choux de Bruxelles »).")
    async def add_household_note(text: str, author: str | None = None) -> HouseholdNote:
        return await container_provider().note_service.add(text, author)

    @server.tool(description="Repas réellement cuisinés ces derniers jours, avec qui les a faits.")
    async def get_cooking_history(days: int = 30) -> list[CookLog]:
        return await container_provider().cooking_service.recent(_today(), days)

    @server.tool(description="Prévoit une recette pour un repas (petit_dej, midi, gouter, soir).")
    async def plan_meal(
        planned_on: date,
        slot: MealSlot,
        recipe_id: UUID,
        cook: str | None = None,
    ) -> PlannedMeal:
        return await container_provider().planning_service.plan(planned_on, slot, recipe_id, cook)

    @server.tool(description="Retire un repas prévu (id donné par list_planned_meals ou plan_meal).")
    async def unplan_meal(meal_id: UUID) -> str:
        await container_provider().planning_service.remove(meal_id)
        return "Repas retiré du planning."

    @server.tool(description="Repas prévus à partir d'aujourd'hui.")
    async def list_planned_meals(days: int = 7) -> list[PlannedMeal]:
        today = _today()
        return await container_provider().planning_service.between(today, today + timedelta(days=days))

    return server
