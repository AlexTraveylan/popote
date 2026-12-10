import { useMemo, useState } from "react"

import { blockingError, useRecipes, useSuggestions } from "../api/hooks"
import { NewRecipeSheet } from "../components/NewRecipeSheet"
import { RecipeCard } from "../components/RecipeCard"
import { RecipeSheet } from "../components/RecipeSheet"
import { Chip, Empty, ErrorNote, Loading } from "../components/ui"
import { useCookToday } from "../components/useCookToday"
import { searchKey } from "../lib/search"
import { useApp } from "../state/AppContext"

const ALL_RECIPES = 100

const cookableLabel = (count: number): string => {
  if (count === 0) return "Aucune recette complète avec ce qu'il y a à la maison"
  if (count === 1) return "1 recette possible avec ce qu'il y a à la maison"
  return `${count} recettes possibles avec ce qu'il y a à la maison`
}

export function TodayPage() {
  const { member, day } = useApp()
  const [complete, setComplete] = useState(true)
  const [quick, setQuick] = useState(false)
  const [liked, setLiked] = useState(false)
  const [dessert, setDessert] = useState(false)
  const [query, setQuery] = useState("")
  const [openedId, setOpenedId] = useState<string | null>(null)
  const [inventing, setInventing] = useState(false)
  const { cook, pending } = useCookToday()

  const everything = useSuggestions({ on: day, member, limit: ALL_RECIPES })
  const filtered = useSuggestions({
    on: day,
    member,
    quick,
    liked,
    tag: dessert ? "dessert" : null,
    limit: ALL_RECIPES,
  })
  const recipes = useRecipes()

  const cookableCount = everything.data?.filter((suggestion) => suggestion.availability.cookable).length
  const visible = useMemo(() => {
    const needle = searchKey(query)
    return (filtered.data ?? []).filter(
      ({ recipe, availability }) =>
        (!complete || availability.cookable) &&
        (!needle ||
          searchKey(`${recipe.title} ${recipe.ingredients.map((i) => i.name).join(" ")}`).includes(needle)),
    )
  }, [filtered.data, complete, query])
  const opened = recipes.data?.find((recipe) => recipe.id === openedId)

  return (
    <div className="page">
      <header className="page-head">
        <h1>On mange quoi ?</h1>
      </header>

      {cookableCount !== undefined && (
        <button
          type="button"
          className={`counter ${cookableCount > 0 ? "is-good" : ""}`}
          onClick={() => setComplete(true)}
        >
          <strong>{cookableCount}</strong>
          <span>{cookableLabel(cookableCount)}</span>
        </button>
      )}

      <button type="button" className="button magic" onClick={() => setInventing(true)}>
        ✨ Rien ne tente ? Une autre idée avec ce qu'on a
      </button>

      <input
        id="today-search"
        className="search"
        type="search"
        placeholder="Contient… (poulet, courgette, crème)"
        value={query}
        onChange={(event) => setQuery(event.target.value)}
      />

      <div className="chips scroll-x">
        <Chip active={!dessert} onClick={() => setDessert(false)}>
          Plats
        </Chip>
        <Chip active={dessert} onClick={() => setDessert(true)}>
          Desserts
        </Chip>
        <Chip active={complete} onClick={() => setComplete(!complete)}>
          J'ai tout
        </Chip>
        <Chip active={liked} onClick={() => setLiked(!liked)}>
          ♥ J'aime
        </Chip>
        <Chip active={quick} onClick={() => setQuick(!quick)}>
          Rapide
        </Chip>
      </div>

      <ErrorNote error={blockingError(filtered) ?? blockingError(everything)} />
      {filtered.isPending && <Loading />}
      {filtered.data && visible.length === 0 && (
        <Empty>
          {complete
            ? "Rien de complet avec ces filtres. Enlève « J'ai tout » pour voir ce qu'il manque, ou demande une idée à ChatGPT."
            : "Aucune recette ne correspond à ces filtres."}
        </Empty>
      )}
      <div className="stack">
        {visible.map((suggestion) => (
          <RecipeCard
            key={suggestion.recipe.id}
            recipe={suggestion.recipe}
            member={member}
            availability={suggestion.availability}
            reasons={suggestion.reasons}
            cooking={pending}
            onOpen={() => setOpenedId(suggestion.recipe.id)}
            onCook={() => cook(suggestion.recipe)}
          />
        ))}
      </div>

      {opened && <RecipeSheet key={opened.id} recipe={opened} onClose={() => setOpenedId(null)} />}
      {inventing && <NewRecipeSheet magic onClose={() => setInventing(false)} />}
    </div>
  )
}
