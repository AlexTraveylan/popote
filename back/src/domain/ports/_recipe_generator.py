from abc import ABC, abstractmethod

from pydantic import BaseModel, Field

from src.domain.entities import RecipeContent, Season, ShoppingChannel, StockCategory, StockKind


class GenerationContext(BaseModel):
    members: list[str]
    member: str | None = None
    quick: bool = False
    season: Season
    available_ingredients: list[str] = Field(default_factory=list)
    expiring_ingredients: list[str] = Field(default_factory=list)
    household_notes: list[str] = Field(default_factory=list)
    member_tastes: list[str] = Field(default_factory=list)
    stock_only: bool = False
    explore: bool = False
    existing_titles: list[str] = Field(default_factory=list)
    known_ingredients: list[str] = Field(default_factory=list)


class StockItemDraft(BaseModel):
    name: str
    kind: StockKind
    category: StockCategory
    channel: ShoppingChannel
    unit: str | None


class RecipeGenerator(ABC):
    @abstractmethod
    async def create(self, request: str, context: GenerationContext) -> RecipeContent:
        pass

    @abstractmethod
    async def rework(
        self,
        recipe: RecipeContent,
        instruction: str,
        context: GenerationContext,
    ) -> RecipeContent:
        pass

    @abstractmethod
    async def describe_stock_item(self, name: str, known_ingredients: list[str]) -> StockItemDraft:
        pass
