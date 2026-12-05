import pytest

from src.domain.names import names_match, normalize_name
from src.domain.units import convert, count_in_label, normalize_unit


class TestNames:
    @pytest.mark.parametrize(
        ("raw", "expected"),
        [
            ("Pommes de terre", "pomme terre"),
            ("Crème fraîche", "creme fraiche"),
            ("  ŒUFS ", "oeuf"),
            ("Bœuf à braiser", "boeuf braiser"),
            ("Huile d'olive", "huile olive"),
            ("Pâte d'ají amarillo", "pate aji amarillo"),
        ],
    )
    def test_normalize_name(self, raw: str, expected: str) -> None:
        # Given
        name = raw

        # When
        normalized = normalize_name(name)

        # Then
        assert normalized == expected

    @pytest.mark.parametrize(
        ("first", "second", "expected"),
        [
            ("crème fraîche", "Crème fraîche épaisse", True),
            ("pommes de terre", "pomme de terre", True),
            ("lardons", "lardons fumés", True),
            ("pommes de terre", "pommes", False),
            ("lardons fumés", "lardons", False),
            ("carottes", "patates douces", False),
            ("tomates", "purée de tomates", False),
            ("oignons", "oignons rouges", True),
            ("oignons", "oignons frits", False),
            ("bœuf", "bœuf à braiser", False),
            ("noix", "noix de cajou", False),
            ("ail", "ail en poudre", False),
            ("raisins", "raisins secs", False),
            ("pommes de terre", "pommes de terre", True),
            ("", "sel", False),
        ],
    )
    def test_names_match(self, first: str, second: str, expected: bool) -> None:
        # Given
        names = (first, second)

        # When
        result = names_match(*names)

        # Then
        assert result is expected


class TestUnits:
    @pytest.mark.parametrize(
        ("quantity", "source", "target", "expected"),
        [
            (1.5, "kg", "g", 1500.0),
            (250, "g", "kg", 0.25),
            (20, "cl", "ml", 200.0),
            (1, "L", "cl", 100.0),
            (3, "pièces", "piece", 3.0),
            (3, None, None, 3.0),
            (2, "g", "piece", None),
            (2, "kg", "l", None),
        ],
    )
    def test_convert(
        self,
        quantity: float,
        source: str | None,
        target: str | None,
        expected: float | None,
    ) -> None:
        # Given
        amount = quantity

        # When
        converted = convert(amount, source, target)

        # Then
        assert converted == expected

    @pytest.mark.parametrize(
        ("label", "unit", "expected"),
        [
            ("Pain de mie aux céréales 14 tranches 500g", "tranche", 14.0),
            ("Véritables merguez 6 pièces 330g", "piece", 6.0),
            ("Poitrine nature tranches fines 2x100g", "tranche", None),
            ("HERTA Poitrine fumée en tranches 2x7 tranches", "tranche", 14.0),
            ("Pain de mie 14 tranches 500g", "g", None),
        ],
    )
    def test_count_in_label(self, label: str, unit: str, expected: float | None) -> None:
        # Given
        product = label

        # When
        counted = count_in_label(product, unit)

        # Then
        assert counted == expected

    def test_normalize_unit_ignores_blank(self) -> None:
        # Given
        unit = "   "

        # When
        normalized = normalize_unit(unit)

        # Then
        assert normalized is None
