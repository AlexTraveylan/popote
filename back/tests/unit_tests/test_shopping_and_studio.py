from datetime import date, timedelta

import pytest
from faker import Faker

from src.domain.entities import (
    MealSlot,
    PurchasedItem,
    RecipeSource,
    ShoppingChannel,
    ShoppingTrip,
    StockCategory,
    StockKind,
)
from src.domain.errors import DuplicateStockItemError
from src.use_cases.stock_service import NewStockItem
from tests.factories import FakeRecipeGenerator, build_container, recipe_content

fake = Faker("fr_FR")
TODAY = date(2026, 11, 21)


def _trip(items: list[PurchasedItem], shopped_on: date = TODAY) -> ShoppingTrip:
    return ShoppingTrip(store=fake.company(), shopped_on=shopped_on, items=items)


class TestShoppingService:
    async def test_record_trip_restocks_existing_and_creates_new_items(self) -> None:
        # Given
        container = build_container()
        await container.stock_service.add(NewStockItem(name="lardons", quantity=0, unit="g"))
        await container.stock_service.add(
            NewStockItem(name="papier toilette", kind=StockKind.HOUSEHOLD, running_low=True),
        )
        trip = _trip(
            [
                PurchasedItem(
                    product_name="AUCHAN Lardons nature 2x150g",
                    stock_name="Lardons",
                    packs=2,
                    pack_quantity=300,
                    pack_unit="g",
                    unit_price=2.76,
                ),
                PurchasedItem(
                    product_name="Papier toilette 12 rouleaux",
                    stock_name="papier toilette",
                    kind=StockKind.HOUSEHOLD,
                    unit_price=4.65,
                ),
                PurchasedItem(product_name="Potimarron 1 pièce", stock_name="potimarron", unit_price=2.49),
            ],
        )

        # When
        await container.shopping_service.record_trip(trip)
        stock = {item.name: item for item in await container.stock_service.list_items()}

        # Then
        assert stock["lardons"].quantity == 600
        assert not stock["papier toilette"].running_low
        assert stock["potimarron"].quantity == 1
        assert stock["potimarron"].unit == "piece"
        assert trip.computed_total == round(2.76 * 2 + 4.65 + 2.49, 2)

    async def test_record_trip_counts_packs_for_item_tracked_in_pieces_and_keeps_names_apart(self) -> None:
        # Given
        container = build_container()
        await container.stock_service.add(NewStockItem(name="mozzarella", quantity=1, unit="piece"))
        await container.stock_service.add(NewStockItem(name="bœuf à braiser", quantity=1, unit="kg"))
        trip = _trip(
            [
                PurchasedItem(
                    product_name="Mozzarella 125g",
                    stock_name="mozzarella",
                    packs=3,
                    pack_quantity=125,
                    pack_unit="g",
                ),
                PurchasedItem(
                    product_name="Steaks de boeuf 260g",
                    stock_name="bœuf",
                    pack_quantity=260,
                    pack_unit="g",
                ),
            ],
        )

        # When
        await container.shopping_service.record_trip(trip)
        stock = {item.name: item for item in await container.stock_service.list_items()}

        # Then
        assert stock["mozzarella"].quantity == 4
        assert stock["bœuf à braiser"].quantity == 1
        assert stock["bœuf"].quantity == 260

    async def test_record_trip_reads_slice_count_in_product_label(self) -> None:
        # Given
        container = build_container()
        await container.stock_service.add(NewStockItem(name="pain de mie", quantity=0, unit="tranche"))
        trip = _trip(
            [
                PurchasedItem(
                    product_name="Pain de mie aux graines 14 tranches 500g",
                    stock_name="pain de mie",
                    kind=StockKind.BREAKFAST_SNACK,
                    packs=2,
                ),
            ],
        )

        # When
        await container.shopping_service.record_trip(trip)
        stock = {item.name: item for item in await container.stock_service.list_items()}

        # Then
        assert stock["pain de mie"].quantity == 28
        assert stock["pain de mie"].unit == "tranche"

    async def test_context_gives_quantity_to_buy_up_to_refill_level(self) -> None:
        # Given
        container = build_container()
        await container.stock_service.add(
            NewStockItem(name="œufs", quantity=4, unit="piece", min_quantity=6, refill_quantity=30),
        )

        # When
        context = await container.shopping_service.context(TODAY)

        # Then
        eggs = next(item for item in context.to_buy_drive if item.name == "œufs")
        assert eggs.refill_quantity == 30
        assert eggs.to_buy_quantity == 26

    async def test_context_lists_items_below_their_minimum(self) -> None:
        # Given
        container = build_container()
        await container.stock_service.add(NewStockItem(name="oeufs", quantity=4, unit="piece", min_quantity=6))
        await container.stock_service.add(NewStockItem(name="farine", quantity=500, unit="g", min_quantity=250))

        # When
        overview = await container.stock_service.overview(TODAY)

        # Then
        assert [(item.name, item.reason, item.min_quantity) for item in overview.to_buy_drive] == [
            ("oeufs", "sous le minimum", 6),
        ]

    async def test_context_separates_drive_market_and_other_suppliers(self) -> None:
        # Given
        container = build_container()
        await container.stock_service.add(NewStockItem(name="sel", kind=StockKind.STAPLE, running_low=True))
        await container.stock_service.add(NewStockItem(name="pommes", kind=StockKind.FRUIT, running_low=True))
        await container.stock_service.add(
            NewStockItem(
                name="café",
                kind=StockKind.BREAKFAST_SNACK,
                channel=ShoppingChannel.OTHER,
                running_low=True,
            ),
        )
        await container.stock_service.add(NewStockItem(name="compotes", kind=StockKind.BREAKFAST_SNACK))
        await container.shopping_service.record_trip(
            _trip([PurchasedItem(product_name="La Baleine sel fin", stock_name="sel", kind=StockKind.STAPLE)]),
            update_stock=False,
        )

        # When
        context = await container.shopping_service.context(TODAY)

        # Then
        assert [item.name for item in context.to_buy_drive] == ["sel"]
        assert context.to_buy_drive[0].preferred_product == "La Baleine sel fin"
        assert [item.name for item in context.to_buy_fresh_market] == ["pommes"]
        assert [item.name for item in context.to_buy_other] == ["café"]
        assert context.members == ["Alex", "Sam"]

    async def test_context_includes_week_history_plan_and_tastes(self) -> None:
        # Given
        container = build_container()
        recipe = await container.recipe_service.create(
            recipe_content("Lomo saltado", [("bœuf", 400, "g")]),
            ["Sam"],
            RecipeSource.SEED,
        )
        await container.cooking_service.cook(recipe.id, "Alex", None, TODAY - timedelta(days=TODAY.weekday()))
        await container.cooking_service.cook(recipe.id, "Alex", None, TODAY - timedelta(days=20))
        await container.planning_service.plan(TODAY + timedelta(days=2), MealSlot.DINNER, recipe.id, "Alex")

        # When
        context = await container.shopping_service.context(TODAY)

        # Then
        assert [line.recipe_title for line in context.cooked_this_week] == ["Lomo saltado"]
        assert context.most_cooked_recently[0].times_cooked == 2
        assert context.upcoming_plan[0].missing == ["bœuf"]
        tastes = {taste.member: taste for taste in context.member_tastes}
        assert tastes["Sam"].likes == ["Lomo saltado"]

    async def test_context_sums_planned_needs_minus_stock(self) -> None:
        # Given
        container = build_container()
        await container.stock_service.add(NewStockItem(name="carottes", quantity=2, unit="piece"))
        await container.stock_service.add(NewStockItem(name="riz basmati", quantity=1, unit="kg"))
        await container.stock_service.add(NewStockItem(name="sel", kind=StockKind.STAPLE))
        await container.stock_service.add(NewStockItem(name="courgettes", quantity=1, unit="piece"))
        chili = await container.recipe_service.create(
            recipe_content("Chili", [("carottes", 2, "piece"), ("riz basmati", 300, "g"), ("sel", None, None)]),
            [],
            RecipeSource.SEED,
        )
        couscous = await container.recipe_service.create(
            recipe_content("Couscous", [("carottes", 4, "pièces"), ("courgettes", 300, "g"), ("navets", 2, "piece")]),
            [],
            RecipeSource.SEED,
        )
        await container.planning_service.plan(TODAY + timedelta(days=1), MealSlot.DINNER, chili.id, None)
        await container.planning_service.plan(TODAY + timedelta(days=2), MealSlot.DINNER, couscous.id, None)

        # When
        context = await container.shopping_service.context(TODAY)

        # Then
        lines = {line.name: line for line in context.to_buy_for_plan}
        assert set(lines) == {"carottes", "navets", "courgettes"}
        assert (lines["carottes"].status, lines["carottes"].to_buy_quantity) == ("a_acheter", 4)
        assert lines["carottes"].for_recipes == ["Chili", "Couscous"]
        assert (lines["navets"].to_buy_quantity, lines["navets"].in_stock) == (2, None)
        assert lines["courgettes"].status == "a_verifier"

    async def test_context_lists_planned_meals_never_cooked(self) -> None:
        # Given
        container = build_container()
        cooked = await container.recipe_service.create(recipe_content("Pâtes", []), [], RecipeSource.SEED)
        skipped = await container.recipe_service.create(recipe_content("Quiche", []), [], RecipeSource.SEED)
        await container.planning_service.plan(TODAY - timedelta(days=5), MealSlot.DINNER, cooked.id, None)
        await container.planning_service.plan(TODAY - timedelta(days=4), MealSlot.DINNER, skipped.id, None)
        await container.cooking_service.cook(cooked.id, "Alex", None, TODAY - timedelta(days=4))

        # When
        context = await container.shopping_service.context(TODAY)

        # Then
        assert context.skipped_planned_meals == ["Quiche"]

    async def test_purchase_history_filters_by_ingredient(self) -> None:
        # Given
        container = build_container()
        await container.shopping_service.record_trip(
            _trip(
                [
                    PurchasedItem(product_name="HARRYS American Sandwich", stock_name="pain de mie"),
                    PurchasedItem(product_name="Comté AOP 350g", stock_name="comté", category=StockCategory.CREMERIE),
                ],
            ),
        )

        # When
        history = await container.shopping_service.purchase_history("pain de mie", 10)

        # Then
        assert [record.product_name for record in history] == ["HARRYS American Sandwich"]


class TestStockService:
    async def test_add_rejects_duplicates_by_normalized_name(self) -> None:
        # Given
        container = build_container()
        await container.stock_service.add(NewStockItem(name="Pommes de terre"))

        # When / Then
        with pytest.raises(DuplicateStockItemError):
            await container.stock_service.add(NewStockItem(name="pomme de terre"))


class TestRecipeStudio:
    async def test_draft_uses_available_stock_and_household_notes(self) -> None:
        # Given
        generator = FakeRecipeGenerator()
        container = build_container(generator)
        await container.stock_service.add(
            NewStockItem(name="courgettes", quantity=2, unit="piece", expires_on=TODAY + timedelta(days=1)),
        )
        await container.stock_service.add(NewStockItem(name="lessive", kind=StockKind.HOUSEHOLD))
        await container.note_service.add("Pas de choux de Bruxelles", "Alex")

        # When
        draft = await container.recipe_studio.draft_new("un plat de saison", "sam", True, True, TODAY)

        # Then
        context = generator.contexts[0]
        assert draft.title == "Idée : un plat de saison"
        assert context.available_ingredients == ["courgettes"]
        assert context.expiring_ingredients == ["courgettes"]
        assert context.household_notes == ["Pas de choux de Bruxelles"]
        assert context.member == "Sam"
        assert context.quick

    async def test_exploration_draft_ignores_stock(self) -> None:
        # Given
        generator = FakeRecipeGenerator()
        container = build_container(generator)
        await container.stock_service.add(
            NewStockItem(name="courgettes", quantity=2, unit="piece", expires_on=TODAY + timedelta(days=1)),
        )

        # When
        await container.recipe_studio.draft_new("une idée thaïe", "sam", False, False, TODAY)

        # Then
        context = generator.contexts[0]
        assert context.explore
        assert context.available_ingredients == []
        assert context.expiring_ingredients == []

    async def test_stock_item_draft_gets_known_names_from_stock_and_recipes(self) -> None:
        # Given
        generator = FakeRecipeGenerator()
        container = build_container(generator)
        await container.stock_service.add(NewStockItem(name="aubergines", quantity=2, unit="piece"))
        await container.recipe_service.create(
            recipe_content("Moussaka", [("aubergine", 3, "piece"), ("bœuf haché", 400, "g")]),
            [],
            RecipeSource.MANUAL,
        )

        # When
        draft = await container.recipe_studio.draft_stock_item("  Aubergin ")

        # Then
        assert generator.requests == ["Aubergin"]
        assert generator.known_ingredients == ["aubergine", "bœuf haché"]
        assert draft.kind is StockKind.INGREDIENT

    async def test_recipe_draft_receives_known_ingredients(self) -> None:
        # Given
        generator = FakeRecipeGenerator()
        container = build_container(generator)
        await container.stock_service.add(NewStockItem(name="lessive", kind=StockKind.HOUSEHOLD))
        await container.stock_service.add(NewStockItem(name="pommes", kind=StockKind.FRUIT))

        # When
        await container.recipe_studio.draft_new("", None, False, False, TODAY)

        # Then
        assert generator.contexts[0].known_ingredients == ["pommes"]

    async def test_rework_returns_draft_without_saving(self) -> None:
        # Given
        container = build_container()
        recipe = await container.recipe_service.create(
            recipe_content("Quiche", [("œufs", 4, "piece")]),
            [],
            RecipeSource.MANUAL,
        )

        # When
        draft = await container.recipe_studio.draft_rework(recipe.id, "sans lardons", None, TODAY)

        # Then
        stored = await container.recipe_service.get(recipe.id)
        assert draft.title == "Quiche (sans lardons)"
        assert stored.title == "Quiche"
