from collections import Counter, defaultdict
from datetime import date, timedelta
from enum import StrEnum
from typing import Final

from pydantic import BaseModel

from src.domain.availability import assess_recipe, find_stock_item
from src.domain.constants import EXPIRING_SOON_DAYS, FAVORITE_PRODUCTS_LIMIT, RECENT_TRIPS_LIMIT
from src.domain.entities import (
    CookLog,
    HouseholdNote,
    MealSlot,
    PlannedMeal,
    Recipe,
    ShoppingChannel,
    ShoppingTrip,
    StockCategory,
    StockItem,
    StockKind,
)
from src.domain.names import normalize_name
from src.domain.suggestions import is_core_recipe
from src.domain.units import convert, normalize_unit

SHOPPING_GUIDANCE: Final = [
    "Ne mets dans le panier du drive que les articles de to_buy_drive, plus ce qu'il faut pour les recettes prévues.",
    "Les articles de to_buy_fresh_market (fruits frais) ne s'achètent jamais au drive : liste-les à part.",
    "Les articles de to_buy_other viennent d'un autre fournisseur : ne les ajoute pas au panier.",
    "Un article « sous le minimum » (min_quantity) sert aussi hors recettes (petit-déj…) : achètes-en "
    "assez pour repasser nettement au-dessus du minimum.",
    "Un ingrédient absent de to_buy_* n'est pas à racheter, même s'il apparaît dans preferred_products ou "
    "recent_trips, sauf pour une recette prévue (to_buy_for_plan) ou choisie avec l'utilisateur.",
    "Quand to_buy_quantity est renseigné (refill_quantity), achète cette quantité pour remplir le stock.",
    "to_buy_for_plan = ce qu'il faut acheter pour les repas prévus (quantités cumulées moins le stock) ; "
    "« a_verifier » quand les unités ne se comparent pas (pièces contre grammes) : estime toi-même.",
    "Menu de la semaine : l'essentiel dans core_recipes (aimées ou souvent faites), 1 à 2 recettes de "
    "discovery_candidates au plus, signalées comme découvertes ; le stock sert à choisir dans le socle.",
    "Évite de reprévoir les recettes de skipped_planned_meals (prévues mais jamais cuisinées).",
    "Privilégie preferred_products (les produits déjà achetés) avant de chercher d'autres références.",
    "Après la commande, appelle record_shopping_trip avec les produits réellement mis au panier.",
]


class StockLine(BaseModel):
    name: str
    kind: StockKind
    category: StockCategory
    channel: ShoppingChannel
    quantity: float | None
    unit: str | None
    expires_on: date | None
    running_low: bool


class ToBuyItem(BaseModel):
    name: str
    kind: StockKind
    category: StockCategory
    channel: ShoppingChannel
    reason: str
    preferred_product: str | None = None
    quantity: float | None = None
    unit: str | None = None
    min_quantity: float | None = None
    refill_quantity: float | None = None
    to_buy_quantity: float | None = None


class PreferredProduct(BaseModel):
    stock_name: str
    product_name: str
    times_bought: int
    last_unit_price: float | None
    last_bought_on: date
    channel: ShoppingChannel


class PantryOverview(BaseModel):
    generated_on: date
    to_buy_drive: list[ToBuyItem]
    to_buy_fresh_market: list[ToBuyItem]
    to_buy_other: list[ToBuyItem]
    expiring_soon: list[StockLine]
    in_stock: list[StockLine]


class PlannedMealNeed(BaseModel):
    planned_on: date
    slot: MealSlot
    recipe_title: str
    cook: str | None
    missing: list[str]


class PlanPurchaseStatus(StrEnum):
    TO_BUY = "a_acheter"
    TO_CHECK = "a_verifier"


class PlanPurchaseLine(BaseModel):
    name: str
    status: PlanPurchaseStatus
    to_buy_quantity: float | None
    unit: str | None
    needed: list[str]
    in_stock: str | None
    for_recipes: list[str]
    preferred_product: str | None = None


class CookedMealLine(BaseModel):
    cooked_on: date
    recipe_title: str
    cooked_by: str


class RecipeFrequency(BaseModel):
    recipe_title: str
    times_cooked: int
    last_cooked_on: date


class MemberTaste(BaseModel):
    member: str
    likes: list[str]
    dislikes: list[str]


class TripSummary(BaseModel):
    shopped_on: date
    store: str
    channel: ShoppingChannel
    total: float | None
    items_count: int


class ShoppingContext(PantryOverview):
    members: list[str]
    notes: list[str]
    guidance: list[str]
    upcoming_plan: list[PlannedMealNeed]
    to_buy_for_plan: list[PlanPurchaseLine]
    skipped_planned_meals: list[str]
    core_recipes: list[str]
    discovery_candidates: list[str]
    cooked_this_week: list[CookedMealLine]
    most_cooked_recently: list[RecipeFrequency]
    member_tastes: list[MemberTaste]
    preferred_products: list[PreferredProduct]
    recent_trips: list[TripSummary]


def _stock_line(item: StockItem) -> StockLine:
    return StockLine(
        name=item.name,
        kind=item.kind,
        category=item.category,
        channel=item.channel,
        quantity=item.quantity,
        unit=item.unit,
        expires_on=item.expires_on,
        running_low=item.running_low,
    )


def preferred_products(trips: list[ShoppingTrip]) -> list[PreferredProduct]:
    counters: dict[str, Counter[str]] = defaultdict(Counter)
    latest: dict[tuple[str, str], tuple[date, float | None, ShoppingChannel, str]] = {}
    for trip in sorted(trips, key=lambda current: current.shopped_on):
        for item in trip.items:
            key = normalize_name(item.stock_name)
            counters[key][item.product_name] += 1
            latest[key, item.product_name] = (trip.shopped_on, item.unit_price, trip.channel, item.stock_name)
    products: list[PreferredProduct] = []
    for key, counter in counters.items():
        product_name, times = counter.most_common(1)[0]
        bought_on, price, channel, stock_name = latest[key, product_name]
        products.append(
            PreferredProduct(
                stock_name=stock_name,
                product_name=product_name,
                times_bought=times,
                last_unit_price=price,
                last_bought_on=bought_on,
                channel=channel,
            ),
        )
    products.sort(key=lambda product: (-product.times_bought, product.stock_name))
    return products[:FAVORITE_PRODUCTS_LIMIT]


def _restock_reason(item: StockItem) -> str:
    if item.is_out:
        return "épuisé"
    if item.below_minimum:
        return "sous le minimum"
    return "bientôt fini"


def _refill_gap(item: StockItem) -> float | None:
    if item.refill_quantity is None:
        return None
    return max(round(item.refill_quantity - max(item.quantity or 0, 0), 3), 0)


def _to_buy(item: StockItem, products: dict[str, str]) -> ToBuyItem:
    return ToBuyItem(
        name=item.name,
        kind=item.kind,
        category=item.category,
        channel=item.channel,
        reason=_restock_reason(item),
        preferred_product=products.get(item.key),
        quantity=item.quantity,
        unit=item.unit,
        min_quantity=item.min_quantity,
        refill_quantity=item.refill_quantity,
        to_buy_quantity=_refill_gap(item),
    )


def build_pantry_overview(
    stock: list[StockItem],
    trips: list[ShoppingTrip],
    today: date,
) -> PantryOverview:
    products = {normalize_name(product.stock_name): product.product_name for product in preferred_products(trips)}
    ordered = sorted(stock, key=lambda item: (item.kind, item.category, item.name.lower()))
    to_buy = [_to_buy(item, products) for item in ordered if item.needs_restock]
    return PantryOverview(
        generated_on=today,
        to_buy_drive=[item for item in to_buy if item.channel is ShoppingChannel.DRIVE],
        to_buy_fresh_market=[item for item in to_buy if item.channel is ShoppingChannel.FRESH_MARKET],
        to_buy_other=[item for item in to_buy if item.channel is ShoppingChannel.OTHER],
        expiring_soon=[_stock_line(item) for item in ordered if item.expires_within(today, EXPIRING_SOON_DAYS)],
        in_stock=[_stock_line(item) for item in ordered if item.is_available],
    )


def week_start(today: date) -> date:
    return today - timedelta(days=today.weekday())


def _recipe_frequencies(logs: list[CookLog]) -> list[RecipeFrequency]:
    grouped: dict[str, list[date]] = defaultdict(list)
    for log in logs:
        grouped[log.recipe_title].append(log.cooked_on)
    frequencies = [
        RecipeFrequency(recipe_title=title, times_cooked=len(dates), last_cooked_on=max(dates))
        for title, dates in grouped.items()
    ]
    frequencies.sort(key=lambda frequency: (-frequency.times_cooked, frequency.recipe_title))
    return frequencies


def _plan_needs(
    plan: list[PlannedMeal],
    recipes: dict[str, Recipe],
    stock: list[StockItem],
    today: date,
) -> list[PlannedMealNeed]:
    needs: list[PlannedMealNeed] = []
    for meal in sorted(plan, key=lambda current: (current.planned_on, current.slot)):
        recipe = recipes.get(str(meal.recipe_id))
        if recipe is None:
            continue
        needs.append(
            PlannedMealNeed(
                planned_on=meal.planned_on,
                slot=meal.slot,
                recipe_title=recipe.title,
                cook=meal.cook,
                missing=assess_recipe(recipe, stock, today).missing,
            ),
        )
    return needs


def _quantity_label(quantity: float | None, unit: str | None) -> str:
    if quantity is None:
        return unit or "quantité libre"
    return f"{quantity:g} {unit}" if unit else f"{quantity:g}"


class _PlanNeed(BaseModel):
    name: str
    stock_item: StockItem | None
    amounts: list[tuple[float | None, str | None]] = []
    recipes: list[str] = []


def _collect_plan_needs(
    plan: list[PlannedMeal],
    recipes: dict[str, Recipe],
    stock: list[StockItem],
) -> list[_PlanNeed]:
    needs: dict[str, _PlanNeed] = {}
    for meal in plan:
        recipe = recipes.get(str(meal.recipe_id))
        if recipe is None:
            continue
        for ingredient in recipe.ingredients:
            if ingredient.optional:
                continue
            item = find_stock_item(ingredient.name, stock)
            key = item.key if item else normalize_name(ingredient.name)
            need = needs.setdefault(key, _PlanNeed(name=item.name if item else ingredient.name, stock_item=item))
            need.amounts.append((ingredient.quantity, normalize_unit(ingredient.unit)))
            if recipe.title not in need.recipes:
                need.recipes.append(recipe.title)
    return list(needs.values())


def _purchase_line(need: _PlanNeed, products: dict[str, str]) -> PlanPurchaseLine | None:
    item = need.stock_item
    if item is not None and not item.is_tracked:
        return None
    unit = item.unit if item is not None else next((unit for quantity, unit in need.amounts if quantity), None)
    converted = [convert(quantity, amount_unit, unit) for quantity, amount_unit in need.amounts if quantity]
    unconvertible = None in converted
    total = sum(value for value in converted if value is not None)
    have = item.quantity if item is not None and item.quantity is not None else 0.0
    shortfall = total - have
    if not unconvertible and item is not None and shortfall <= 0:
        return None
    return PlanPurchaseLine(
        name=need.name,
        status=PlanPurchaseStatus.TO_CHECK if unconvertible else PlanPurchaseStatus.TO_BUY,
        to_buy_quantity=round(shortfall, 2) if shortfall > 0 else None,
        unit=unit,
        needed=[_quantity_label(quantity, amount_unit) for quantity, amount_unit in need.amounts],
        in_stock=_quantity_label(item.quantity, item.unit) if item is not None else None,
        for_recipes=need.recipes,
        preferred_product=products.get(normalize_name(need.name)),
    )


def build_plan_purchases(
    plan: list[PlannedMeal],
    recipes: list[Recipe],
    stock: list[StockItem],
    trips: list[ShoppingTrip],
) -> list[PlanPurchaseLine]:
    products = {normalize_name(product.stock_name): product.product_name for product in preferred_products(trips)}
    needs = _collect_plan_needs(plan, {str(recipe.id): recipe for recipe in recipes}, stock)
    lines = [line for line in (_purchase_line(need, products) for need in needs) if line is not None]
    return sorted(lines, key=lambda line: (line.status, line.name.lower()))


def skipped_planned_meals(past_plan: list[PlannedMeal], logs: list[CookLog], recipes: list[Recipe]) -> list[str]:
    titles = {str(recipe.id): recipe.title for recipe in recipes}
    cooked = {(log.recipe_id, log.cooked_on) for log in logs}
    skipped = [
        titles[str(meal.recipe_id)]
        for meal in past_plan
        if str(meal.recipe_id) in titles
        and not any((meal.recipe_id, meal.planned_on + timedelta(days=shift)) in cooked for shift in (-1, 0, 1))
    ]
    return sorted(set(skipped))


def _member_tastes(members: list[str], recipes: list[Recipe]) -> list[MemberTaste]:
    return [
        MemberTaste(
            member=member,
            likes=sorted(recipe.title for recipe in recipes if member in recipe.fans),
            dislikes=sorted(recipe.title for recipe in recipes if member in recipe.dislikes),
        )
        for member in members
    ]


def _trip_summaries(trips: list[ShoppingTrip]) -> list[TripSummary]:
    recent = sorted(trips, key=lambda trip: trip.shopped_on, reverse=True)[:RECENT_TRIPS_LIMIT]
    return [
        TripSummary(
            shopped_on=trip.shopped_on,
            store=trip.store,
            channel=trip.channel,
            total=trip.computed_total,
            items_count=len(trip.items),
        )
        for trip in recent
    ]


def build_shopping_context(
    *,
    members: list[str],
    stock: list[StockItem],
    recipes: list[Recipe],
    recent_logs: list[CookLog],
    plan: list[PlannedMeal],
    past_plan: list[PlannedMeal],
    trips: list[ShoppingTrip],
    notes: list[HouseholdNote],
    today: date,
) -> ShoppingContext:
    overview = build_pantry_overview(stock, trips, today)
    monday = week_start(today)
    return ShoppingContext(
        **overview.model_dump(),
        members=members,
        notes=[note.text for note in notes],
        guidance=SHOPPING_GUIDANCE,
        upcoming_plan=_plan_needs(plan, {str(recipe.id): recipe for recipe in recipes}, stock, today),
        to_buy_for_plan=build_plan_purchases(plan, recipes, stock, trips),
        skipped_planned_meals=skipped_planned_meals(past_plan, recent_logs, recipes),
        core_recipes=sorted(recipe.title for recipe in recipes if is_core_recipe(recipe, recent_logs)),
        discovery_candidates=sorted(
            recipe.title for recipe in recipes if not is_core_recipe(recipe, recent_logs) and not recipe.dislikes
        ),
        cooked_this_week=[
            CookedMealLine(cooked_on=log.cooked_on, recipe_title=log.recipe_title, cooked_by=log.cooked_by)
            for log in sorted(recent_logs, key=lambda current: current.cooked_on)
            if log.cooked_on >= monday
        ],
        most_cooked_recently=_recipe_frequencies(recent_logs),
        member_tastes=_member_tastes(members, recipes),
        preferred_products=preferred_products(trips),
        recent_trips=_trip_summaries(trips),
    )
