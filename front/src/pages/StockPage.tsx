import { type FormEvent, useMemo, useState } from "react"

import { api, type NewStockItem, type StockPatch } from "../api/client"
import { blockingError, useApiMutation, useRecipes, useStock } from "../api/hooks"
import type { ShoppingChannel, StockCategory, StockItem, StockKind } from "../api/schemas"
import { Sheet } from "../components/Sheet"
import { SwipeToDelete } from "../components/SwipeToDelete"
import { Badge, Chip, Empty, ErrorNote, Loading } from "../components/ui"
import { daysBetween, expiryLabel } from "../lib/dates"
import {
  CATEGORY_LABELS,
  categoryAfterKindChange,
  categoryOptions,
  CHANNEL_LABELS,
  DEFAULT_CATEGORY,
  formatQuantity,
  KIND_HINTS,
  KIND_LABELS,
  STOCK_KINDS,
  tracksQuantity,
  UNIT_LABELS,
  unitOptions,
} from "../lib/labels"
import { searchKey } from "../lib/search"
import { useApp } from "../state/AppContext"

const STEP_BY_UNIT: Record<string, number> = { g: 50, ml: 50, cl: 5, kg: 0.25, l: 0.25 }

const stepFor = (unit: string | null): number => (unit ? (STEP_BY_UNIT[unit] ?? 1) : 1)

const restorable = (item: StockItem): NewStockItem => ({
  name: item.name,
  kind: item.kind,
  category: item.category,
  channel: item.channel,
  quantity: item.quantity,
  unit: item.unit,
  expires_on: item.expires_on,
  running_low: item.running_low,
  min_quantity: item.min_quantity,
  refill_quantity: item.refill_quantity,
})

function StockRow({
  item,
  open,
  onOpenChange,
  onEdit,
}: {
  item: StockItem
  open: boolean
  onOpenChange: (open: boolean) => void
  onEdit: () => void
}) {
  const { day, notify } = useApp()
  const update = useApiMutation((patch: StockPatch) => api.updateStockItem(item.id, patch))
  const runningLow = useApiMutation((value: boolean) => api.setRunningLow(item.id, value))
  const remove = useApiMutation(() => api.deleteStockItem(item.id))
  const restore = useApiMutation(() => api.addStockItem(restorable(item)))
  const expiringIn = item.expires_on ? daysBetween(day, item.expires_on) : null
  const step = stepFor(item.unit)

  const deleteItem = () =>
    remove.mutate(undefined, {
      onSuccess: () =>
        notify({
          message: `${item.name} supprimé du stock.`,
          actionLabel: "Annuler",
          onAction: () => restore.mutate(),
        }),
    })

  return (
    <SwipeToDelete
      open={open}
      label={item.name}
      disabled={remove.isPending}
      className={`stock-row ${item.quantity === null ? "" : "counted"} ${item.needs_restock ? "needs" : ""}`}
      onOpenChange={onOpenChange}
      onDelete={deleteItem}
    >
      <button type="button" className="stock-name" onClick={onEdit}>
        <strong>{item.name}</strong>
        {item.expires_on && expiringIn !== null && (
          <Badge tone={expiringIn < 0 ? "bad" : expiringIn <= 3 ? "warn" : "neutral"}>
            {expiryLabel(item.expires_on, day)}
          </Badge>
        )}
        {item.is_out && <Badge tone="bad">épuisé</Badge>}
        {item.below_minimum && !item.is_out && <Badge tone="warn">sous le minimum</Badge>}
        {item.channel !== "drive" && <Badge>{CHANNEL_LABELS[item.channel]}</Badge>}
      </button>
      {item.quantity !== null && (
        <div className="stepper compact">
          <button
            type="button"
            className="icon-button"
            aria-label={`Retirer ${item.name}`}
            onClick={() => update.mutate({ quantity: Math.max(0, (item.quantity ?? 0) - step) })}
          >
            −
          </button>
          <output>{formatQuantity(item.quantity, item.unit)}</output>
          <button
            type="button"
            className="icon-button"
            aria-label={`Ajouter ${item.name}`}
            onClick={() => update.mutate({ quantity: (item.quantity ?? 0) + step })}
          >
            +
          </button>
        </div>
      )}
      {item.quantity === null && (
        <label className="check low-check">
          <input
            type="checkbox"
            checked={item.running_low}
            onChange={(event) => runningLow.mutate(event.target.checked)}
          />
          bientôt plus
        </label>
      )}
    </SwipeToDelete>
  )
}

type Draft = {
  name: string
  kind: StockKind
  category: StockCategory
  channel: ShoppingChannel
  quantity: string
  unit: string
  expiresOn: string
  minQuantity: string
  refillQuantity: string
  runningLow: boolean
}

const draftFrom = (item: StockItem | null, kind: StockKind): Draft => ({
  name: item?.name ?? "",
  kind: item?.kind ?? kind,
  category: item?.category ?? DEFAULT_CATEGORY[kind],
  channel: item?.channel ?? (kind === "fruit" ? "marche" : "drive"),
  quantity: item?.quantity === null || item?.quantity === undefined ? "" : String(item.quantity),
  unit: item?.unit ?? "piece",
  expiresOn: item?.expires_on ?? "",
  minQuantity:
    item?.min_quantity === null || item?.min_quantity === undefined ? "" : String(item.min_quantity),
  refillQuantity:
    item?.refill_quantity === null || item?.refill_quantity === undefined ? "" : String(item.refill_quantity),
  runningLow: item?.running_low ?? false,
})

const parseAmount = (value: string): number | null => {
  const parsed = Number.parseFloat(value.replace(",", "."))
  return Number.isFinite(parsed) ? parsed : null
}

function StockItemSheet({
  item,
  kind,
  onClose,
}: {
  item: StockItem | null
  kind: StockKind
  onClose: () => void
}) {
  const { notify, generationEnabled } = useApp()
  const stock = useStock()
  const recipes = useRecipes()
  const [draft, setDraft] = useState<Draft>(draftFrom(item, kind))
  const [confirmDelete, setConfirmDelete] = useState(false)
  const set = (change: Partial<Draft>) => setDraft((current) => ({ ...current, ...change }))
  const counted = tracksQuantity(draft.kind)
  const shelves = categoryOptions(draft.kind, draft.category)
  const knownNames = useMemo(() => {
    const names = [
      ...(stock.data ?? []).map((current) => current.name),
      ...(recipes.data ?? []).flatMap((recipe) => recipe.ingredients.map((ingredient) => ingredient.name)),
    ]
    return [...new Map(names.map((name) => [searchKey(name), name])).values()].sort((a, b) =>
      a.localeCompare(b),
    )
  }, [stock.data, recipes.data])
  const fill = useApiMutation((name: string) => api.draftStockItem(name))
  const fillWithChatGpt = () =>
    fill.mutate(draft.name.trim(), {
      onSuccess: (proposal) =>
        set({
          name: proposal.name,
          kind: proposal.kind,
          category: proposal.category,
          channel: proposal.channel,
          unit: proposal.unit ?? "piece",
        }),
    })

  const save = useApiMutation((value: Draft) => {
    const counted = tracksQuantity(value.kind)
    const quantity = counted ? parseAmount(value.quantity) : null
    const minQuantity = counted ? parseAmount(value.minQuantity) : null
    const refillQuantity = counted ? parseAmount(value.refillQuantity) : null
    const expiresOn = counted ? value.expiresOn : ""
    const common = {
      name: value.name.trim(),
      kind: value.kind,
      category: value.category,
      channel: value.channel,
      running_low: counted ? false : value.runningLow,
    }
    if (item === null) {
      return api.addStockItem({
        ...common,
        quantity,
        unit: quantity === null ? null : value.unit.trim() || null,
        expires_on: expiresOn || null,
        min_quantity: minQuantity,
        refill_quantity: refillQuantity,
      })
    }
    return api.updateStockItem(item.id, {
      ...common,
      unit: value.unit.trim() || undefined,
      ...(quantity === null ? { clear_quantity: true } : { quantity }),
      ...(expiresOn ? { expires_on: expiresOn } : { clear_expiry: true }),
      ...(minQuantity === null ? { clear_min_quantity: true } : { min_quantity: minQuantity }),
      ...(refillQuantity === null ? { clear_refill_quantity: true } : { refill_quantity: refillQuantity }),
    })
  })
  const remove = useApiMutation(() => api.deleteStockItem(item?.id ?? ""))

  const submit = (event: FormEvent) => {
    event.preventDefault()
    save.mutate(draft, {
      onSuccess: (saved) => {
        notify({ message: item ? `${saved.name} enregistré.` : `${saved.name} est maintenant suivi.` })
        onClose()
      },
    })
  }

  return (
    <Sheet title={item ? item.name : "Nouvel article à suivre"} onClose={onClose}>
      <form className="form" onSubmit={submit}>
        {item === null && (
          <p className="hint">
            Pour ajouter quelque chose que le foyer utilise, comme le sel ou la levure. Ce n'est pas un achat
            : rien n'est compté dans les courses.
          </p>
        )}
        <label className="field">
          <span>Nom générique</span>
          <input
            id="stock-name"
            required
            placeholder="Ex. levure boulangère"
            list="known-ingredients"
            autoComplete="off"
            value={draft.name}
            onChange={(event) => set({ name: event.target.value })}
          />
          <datalist id="known-ingredients">
            {knownNames.map((name) => (
              <option key={name} value={name} />
            ))}
          </datalist>
        </label>
        {item === null && generationEnabled && (
          <button
            type="button"
            className="button magic"
            disabled={fill.isPending || draft.name.trim().length < 2}
            onClick={fillWithChatGpt}
          >
            {fill.isPending ? "ChatGPT réfléchit…" : "✨ Remplir le reste avec ChatGPT"}
          </button>
        )}
        <ErrorNote error={fill.error} />
        <div className="field-row">
          <label className="field">
            <span>Famille</span>
            <select
              id="stock-kind"
              value={draft.kind}
              onChange={(event) => {
                const next = event.target.value as StockKind
                set({
                  kind: next,
                  channel: next === "fruit" ? "marche" : draft.channel,
                  category: categoryAfterKindChange(draft.category, draft.kind, next),
                })
              }}
            >
              {STOCK_KINDS.map((current) => (
                <option key={current} value={current}>
                  {KIND_LABELS[current]}
                </option>
              ))}
            </select>
          </label>
          {shelves.length > 1 && (
            <label className="field">
              <span>Rayon du magasin</span>
              <select
                id="stock-category"
                value={draft.category}
                onChange={(event) => set({ category: event.target.value as StockCategory })}
              >
                {shelves.map((current) => (
                  <option key={current} value={current}>
                    {CATEGORY_LABELS[current]}
                  </option>
                ))}
              </select>
            </label>
          )}
        </div>
        <p className="hint">
          {counted
            ? "Cuisine : la quantité baisse quand une recette l'utilise et remonte avec les courses. Avec un minimum, il part dans les courses dès qu'il passe dessous ; sans minimum, seulement quand un repas prévu en a besoin."
            : "Pas de quantité : coche « bientôt plus » quand il faut en racheter."}
          {shelves.length > 1 && " Le rayon range la liste de courses."}
        </p>
        <label className="field">
          <span>Où l'acheter</span>
          <select
            id="stock-channel"
            value={draft.channel}
            onChange={(event) => set({ channel: event.target.value as ShoppingChannel })}
          >
            {(Object.keys(CHANNEL_LABELS) as ShoppingChannel[]).map((current) => (
              <option key={current} value={current}>
                {CHANNEL_LABELS[current]}
              </option>
            ))}
          </select>
        </label>

        {counted && (
          <>
            <div className="field-row">
              <label className="field">
                <span>Quantité à la maison</span>
                <input
                  id="stock-quantity"
                  required
                  inputMode="decimal"
                  value={draft.quantity}
                  onChange={(event) => set({ quantity: event.target.value })}
                />
              </label>
              <label className="field">
                <span>Unité</span>
                <select
                  id="stock-unit"
                  value={draft.unit}
                  onChange={(event) => set({ unit: event.target.value })}
                >
                  {unitOptions(draft.unit).map((unit) => (
                    <option key={unit} value={unit}>
                      {UNIT_LABELS[unit] ?? unit}
                    </option>
                  ))}
                </select>
              </label>
            </div>
            <label className="field">
              <span>À consommer avant</span>
              <input
                id="stock-expiry"
                type="date"
                value={draft.expiresOn}
                onChange={(event) => set({ expiresOn: event.target.value })}
              />
            </label>
            <label className="field">
              <span>Toujours en avoir au moins (vide = seulement pour les recettes)</span>
              <input
                id="stock-min-quantity"
                inputMode="decimal"
                placeholder="Ex. 6 pour les œufs du petit-déj"
                value={draft.minQuantity}
                onChange={(event) => set({ minQuantity: event.target.value })}
              />
            </label>
            <p className="hint">
              En dessous, l'article passe tout seul dans les courses (0 = le racheter quand il n'y en a plus).
              Vide : épuisé, il ne revient que si un repas prévu en a besoin.
            </p>
            <label className="field">
              <span>Remplir jusqu'à (facultatif)</span>
              <input
                id="stock-refill-quantity"
                inputMode="decimal"
                placeholder="Ex. 30 œufs après les courses"
                value={draft.refillQuantity}
                onChange={(event) => set({ refillQuantity: event.target.value })}
              />
            </label>
            <p className="hint">Les courses proposent d'acheter de quoi revenir à cette quantité.</p>
          </>
        )}

        {!counted && (
          <label className="check">
            <input
              type="checkbox"
              checked={draft.runningLow}
              onChange={(event) => set({ runningLow: event.target.checked })}
            />
            Bientôt plus : à mettre dans les prochaines courses
          </label>
        )}

        <ErrorNote error={save.error ?? remove.error} />
        <button type="submit" className="button primary" disabled={save.isPending}>
          {item ? "Enregistrer" : "Suivre cet article"}
        </button>
        {item &&
          (confirmDelete ? (
            <button
              type="button"
              className="button danger"
              onClick={() => remove.mutate(undefined, { onSuccess: onClose })}
            >
              Confirmer : supprimer {item.name} du stock
            </button>
          ) : (
            <button type="button" className="button ghost" onClick={() => setConfirmDelete(true)}>
              Supprimer du stock
            </button>
          ))}
      </form>
    </Sheet>
  )
}

export function StockPage() {
  const stock = useStock()
  const [kind, setKind] = useState<StockKind>("ingredient")
  const [onlyToBuy, setOnlyToBuy] = useState(false)
  const [query, setQuery] = useState("")
  const [editing, setEditing] = useState<StockItem | null>(null)
  const [adding, setAdding] = useState(false)
  const [swipedId, setSwipedId] = useState<string | null>(null)

  const counts = useMemo(() => {
    const result = new Map<StockKind, number>()
    for (const item of stock.data ?? []) {
      if (item.needs_restock) result.set(item.kind, (result.get(item.kind) ?? 0) + 1)
    }
    return result
  }, [stock.data])

  const needle = searchKey(query)
  const everywhere = needle !== "" || onlyToBuy

  const groups = useMemo(() => {
    const items = (stock.data ?? []).filter(
      (item) =>
        (everywhere || item.kind === kind) &&
        (!onlyToBuy || item.needs_restock) &&
        (!needle || searchKey(item.name).includes(needle)),
    )
    const byTitle = new Map<string, StockItem[]>()
    for (const item of items) {
      const title = everywhere ? KIND_LABELS[item.kind] : CATEGORY_LABELS[item.category]
      byTitle.set(title, [...(byTitle.get(title) ?? []), item])
    }
    return [...byTitle.entries()]
  }, [stock.data, kind, onlyToBuy, needle, everywhere])

  const showKind = (next: StockKind) => {
    setKind(next)
    setQuery("")
    setOnlyToBuy(false)
  }

  return (
    <div className="page">
      <header className="page-head">
        <h1>Stock</h1>
        <button type="button" className="button primary" onClick={() => setAdding(true)}>
          + Nouvel article
        </button>
      </header>

      <div className="toolbar">
        <input
          id="stock-search"
          className="search"
          type="search"
          placeholder="Chercher dans tout le stock"
          value={query}
          onChange={(event) => setQuery(event.target.value)}
        />
        <Chip active={onlyToBuy} onClick={() => setOnlyToBuy(!onlyToBuy)}>
          À racheter
        </Chip>
      </div>

      <div className="segmented scroll-x" role="tablist">
        {STOCK_KINDS.map((current) => (
          <button
            key={current}
            type="button"
            role="tab"
            aria-selected={!everywhere && kind === current}
            className={!everywhere && kind === current ? "is-active" : ""}
            onClick={() => showKind(current)}
          >
            {KIND_LABELS[current]}
            {(counts.get(current) ?? 0) > 0 && <span className="count">{counts.get(current)}</span>}
          </button>
        ))}
      </div>
      <p className="hint">
        {everywhere
          ? "Résultats dans toutes les familles. Touche une famille pour revenir à son rayonnage."
          : `${KIND_HINTS[kind]} Glisse un article vers la gauche pour le supprimer.`}
      </p>

      <ErrorNote error={blockingError(stock)} />
      {stock.isPending && <Loading />}
      {stock.data && groups.length === 0 && (
        <Empty>{everywhere ? "Aucun article ne correspond." : "Rien ici pour le moment."}</Empty>
      )}
      {groups.map(([title, items]) => (
        <section className="block" key={title}>
          <h2 className="eyebrow">{title}</h2>
          <ul className="stock-list">
            {items.map((item) => (
              <StockRow
                key={item.id}
                item={item}
                open={swipedId === item.id}
                onOpenChange={(open) => setSwipedId(open ? item.id : null)}
                onEdit={() => setEditing(item)}
              />
            ))}
          </ul>
        </section>
      ))}

      {(adding || editing) && (
        <StockItemSheet
          key={editing?.id ?? "new"}
          item={editing}
          kind={kind}
          onClose={() => {
            setAdding(false)
            setEditing(null)
          }}
        />
      )}
    </div>
  )
}
