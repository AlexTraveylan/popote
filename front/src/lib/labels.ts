import type { RecipeTag, Season, ShoppingChannel, StockCategory, StockKind } from "../api/schemas"

export const KIND_LABELS: Record<StockKind, string> = {
  ingredient: "Cuisine",
  basique: "Basiques",
  petit_dej_gouter: "Petit-déj & goûters",
  fruit: "Fruits",
  maison: "Maison",
}

export const KIND_HINTS: Record<StockKind, string> = {
  ingredient:
    "Tout ce qui sert dans une recette, même si on en mange aussi au petit-déj (œufs, bacon, pain de mie) : quantités et dates.",
  basique:
    "Ce qu'on ne compte pas, même s'il sert en recette : sel, huile, épices, farine, sucre, miel… Coche « bientôt plus » pour le racheter.",
  petit_dej_gouter: "Ce qui ne sert jamais en recette : céréales, biscuits, compotes, yaourts à boire, jus.",
  fruit: "Fruits frais, achetés au marché, jamais au drive.",
  maison: "Papier toilette, dentifrice, pastilles, croquettes…",
}

export const CATEGORY_LABELS: Record<StockCategory, string> = {
  fruits_legumes: "Fruits et légumes",
  viande_poisson: "Viande et poisson",
  charcuterie: "Charcuterie",
  cremerie: "Crèmerie",
  epicerie_salee: "Épicerie salée",
  epicerie_sucree: "Épicerie sucrée",
  surgeles: "Surgelés",
  pain: "Pain",
  boissons: "Boissons",
  hygiene: "Hygiène",
  entretien: "Entretien",
  animaux: "Animaux",
  autre: "Autre",
}

export const CHANNEL_LABELS: Record<ShoppingChannel, string> = {
  drive: "Drive",
  marche: "Marché",
  autre: "Autre fournisseur",
}

export const TAG_LABELS: Record<RecipeTag, string> = {
  rapide: "Rapide",
  vegetarien: "Végétarien",
  poisson: "Poisson",
  peruvien: "Pérou",
  mijote: "Mijoté",
  leger: "Léger",
  a_congeler: "Se congèle",
  invites: "Invités",
  enfants: "Enfants",
  dessert: "Dessert",
  petit_dej: "Petit-déj",
}

export const SEASON_LABELS: Record<Season, string> = {
  printemps: "Printemps",
  ete: "Été",
  automne: "Automne",
  hiver: "Hiver",
}

export const SEASON_ICONS: Record<Season, string> = {
  printemps: "🌱",
  ete: "☀️",
  automne: "🍂",
  hiver: "❄️",
}

export const SEASON_OF: Record<Season, string> = {
  printemps: "de printemps",
  ete: "d'été",
  automne: "d'automne",
  hiver: "d'hiver",
}

export const SEASONS: Season[] = ["printemps", "ete", "automne", "hiver"]

export const seasonLabel = (season: Season): string => `${SEASON_ICONS[season]} ${SEASON_LABELS[season]}`

export const seasonsSummary = (seasons: readonly Season[]): string =>
  seasons.length === 0 ? "Toute l'année" : seasons.map(seasonLabel).join(" · ")

export const STOCK_KINDS: StockKind[] = ["ingredient", "basique", "petit_dej_gouter", "fruit", "maison"]
export const RECIPE_TAGS = Object.keys(TAG_LABELS) as RecipeTag[]
export const STOCK_CATEGORIES = Object.keys(CATEGORY_LABELS) as StockCategory[]

export const DEFAULT_CATEGORY: Record<StockKind, StockCategory> = {
  ingredient: "fruits_legumes",
  basique: "epicerie_salee",
  petit_dej_gouter: "epicerie_sucree",
  fruit: "fruits_legumes",
  maison: "entretien",
}

export const KIND_CATEGORIES: Record<StockKind, readonly StockCategory[]> = {
  ingredient: [
    "fruits_legumes",
    "viande_poisson",
    "charcuterie",
    "cremerie",
    "epicerie_salee",
    "epicerie_sucree",
    "surgeles",
    "pain",
    "boissons",
    "autre",
  ],
  basique: ["epicerie_salee", "epicerie_sucree", "surgeles", "cremerie", "autre"],
  petit_dej_gouter: ["epicerie_sucree", "cremerie", "charcuterie", "pain", "boissons", "autre"],
  fruit: ["fruits_legumes"],
  maison: ["entretien", "hygiene", "animaux", "autre"],
}

export const categoryOptions = (kind: StockKind, current: StockCategory): StockCategory[] =>
  KIND_CATEGORIES[kind].includes(current) ? [...KIND_CATEGORIES[kind]] : [...KIND_CATEGORIES[kind], current]

export const categoryAfterKindChange = (
  current: StockCategory,
  previousKind: StockKind,
  nextKind: StockKind,
): StockCategory =>
  current !== DEFAULT_CATEGORY[previousKind] && KIND_CATEGORIES[nextKind].includes(current)
    ? current
    : DEFAULT_CATEGORY[nextKind]

export const UNIT_LABELS: Record<string, string> = {
  piece: "pièce",
  g: "g",
  kg: "kg",
  ml: "ml",
  cl: "cl",
  l: "l",
  tranche: "tranche",
}

export const unitOptions = (current: string): string[] =>
  current === "" || current in UNIT_LABELS ? Object.keys(UNIT_LABELS) : [...Object.keys(UNIT_LABELS), current]

export const tracksQuantity = (kind: StockKind): boolean => kind === "ingredient"

export const formatQuantity = (quantity: number | null, unit: string | null): string => {
  if (quantity === null) return ""
  const rounded = Number.isInteger(quantity) ? String(quantity) : quantity.toFixed(2).replace(/\.?0+$/, "")
  if (!unit || unit === "piece") return unit === "piece" ? `${rounded} pc` : rounded
  return `${rounded} ${unit}`
}
