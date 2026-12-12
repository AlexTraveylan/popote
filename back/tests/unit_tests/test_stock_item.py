from datetime import date, timedelta

import pytest
from faker import Faker

from src.domain.entities import ShoppingChannel, StockItem, StockKind, default_channel

fake = Faker("fr_FR")
TODAY = date(2026, 11, 21)


class TestStockItem:
    def test_consume_converts_units_and_never_goes_negative(self) -> None:
        # Given
        item = StockItem(name=fake.word(), quantity=0.5, unit="kg")

        # When
        consumed = item.consume(800, "g")

        # Then
        assert consumed == 0.5
        assert item.quantity == 0
        assert item.is_out
        assert not item.needs_restock

    @pytest.mark.parametrize(("min_quantity", "expected"), [(None, False), (0, True), (6, True)])
    def test_out_cooking_item_is_restocked_only_with_a_minimum(
        self, min_quantity: float | None, expected: bool
    ) -> None:
        # Given
        item = StockItem(name=fake.word(), quantity=0, unit="piece", min_quantity=min_quantity)

        # When
        needs_restock = item.needs_restock

        # Then
        assert needs_restock is expected

    def test_consume_untracked_staple_counts_nothing(self) -> None:
        # Given
        item = StockItem(name="sel", kind=StockKind.STAPLE)

        # When
        consumed = item.consume(1, "pincée")

        # Then
        assert consumed is None
        assert item.is_available

    def test_restock_clears_running_low_and_keeps_earliest_expiry(self) -> None:
        # Given
        item = StockItem(name="lardons", quantity=150, unit="g", expires_on=TODAY, running_low=True)

        # When
        item.restock(300, "g", TODAY + timedelta(days=10))

        # Then
        assert item.quantity == 450
        assert item.expires_on == TODAY
        assert not item.running_low

    def test_restock_after_empty_takes_new_expiry(self) -> None:
        # Given
        item = StockItem(name="saumon", quantity=0, unit="g", expires_on=TODAY - timedelta(days=5))

        # When
        item.restock(500, "g", TODAY + timedelta(days=2))

        # Then
        assert item.quantity == 500
        assert item.expires_on == TODAY + timedelta(days=2)

    def test_restock_empty_item_takes_unit_of_purchase_when_units_differ(self) -> None:
        # Given
        item = StockItem(name="pain de mie", quantity=0, unit="tranche")

        # When
        item.restock(500, "g", None)

        # Then
        assert item.quantity == 500
        assert item.unit == "g"

    @pytest.mark.parametrize(
        ("days_left", "expected"),
        [(0, True), (3, True), (4, False)],
    )
    def test_expires_within(self, days_left: int, expected: bool) -> None:
        # Given
        item = StockItem(name=fake.word(), quantity=1, unit="piece", expires_on=TODAY + timedelta(days=days_left))

        # When
        expiring = item.expires_within(TODAY, 3)

        # Then
        assert expiring is expected

    @pytest.mark.parametrize(
        "kind",
        [StockKind.STAPLE, StockKind.BREAKFAST_SNACK, StockKind.FRUIT, StockKind.HOUSEHOLD],
    )
    def test_only_cooking_items_keep_a_quantity(self, kind: StockKind) -> None:
        # Given
        item = StockItem(name=fake.word(), kind=kind, quantity=2, unit="kg", expires_on=TODAY, min_quantity=1)

        # When
        item.follow_kind_tracking()

        # Then
        assert (item.quantity, item.unit, item.expires_on, item.min_quantity) == (None, None, None, None)

    def test_cooking_item_without_quantity_becomes_staple(self) -> None:
        # Given
        item = StockItem(name=fake.word(), kind=StockKind.INGREDIENT)

        # When
        item.follow_kind_tracking()

        # Then
        assert item.kind is StockKind.STAPLE

    @pytest.mark.parametrize(
        ("quantity", "expected"),
        [(5, True), (6, False), (12, False)],
    )
    def test_item_below_its_minimum_needs_restock(self, quantity: float, expected: bool) -> None:
        # Given
        item = StockItem(name=fake.word(), quantity=quantity, unit="piece", min_quantity=6)

        # When
        needs_restock = item.needs_restock

        # Then
        assert (item.below_minimum, needs_restock) == (expected, expected)

    def test_untracked_item_is_never_below_minimum(self) -> None:
        # Given
        item = StockItem(name=fake.word(), min_quantity=6)

        # When
        below = item.below_minimum

        # Then
        assert not below

    def test_cooking_item_with_quantity_stays_in_cooking(self) -> None:
        # Given
        item = StockItem(name=fake.word(), quantity=3, unit="piece", expires_on=TODAY, running_low=True)

        # When
        item.follow_kind_tracking()

        # Then
        assert (item.kind, item.quantity, item.expires_on, item.running_low) == (StockKind.INGREDIENT, 3, TODAY, False)

    @pytest.mark.parametrize(
        ("kind", "channel"),
        [
            (StockKind.FRUIT, ShoppingChannel.FRESH_MARKET),
            (StockKind.INGREDIENT, ShoppingChannel.DRIVE),
            (StockKind.BREAKFAST_SNACK, ShoppingChannel.DRIVE),
            (StockKind.HOUSEHOLD, ShoppingChannel.DRIVE),
        ],
    )
    def test_default_channel(self, kind: StockKind, channel: ShoppingChannel) -> None:
        # Given
        stock_kind = kind

        # When
        result = default_channel(stock_kind)

        # Then
        assert result is channel
