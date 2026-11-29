import { type DehydratedState, dehydrate, hydrate, type QueryClient } from "@tanstack/react-query"

import { isFresh } from "../lib/queries"

const STORAGE_KEY = "popote-cache-v1"
const SAVE_DELAY_MS = 1000

type SavedCache = { savedAt: number; state: DehydratedState }

export const restoreCache = (client: QueryClient): void => {
  try {
    const raw = window.localStorage.getItem(STORAGE_KEY)
    if (raw === null) return
    const saved = JSON.parse(raw) as SavedCache
    if (isFresh(saved.savedAt, Date.now())) hydrate(client, saved.state)
  } catch {
    return
  }
}

export const persistCache = (client: QueryClient): (() => void) => {
  let timer: number | undefined
  return client.getQueryCache().subscribe(() => {
    window.clearTimeout(timer)
    timer = window.setTimeout(() => {
      try {
        const saved: SavedCache = { savedAt: Date.now(), state: dehydrate(client) }
        window.localStorage.setItem(STORAGE_KEY, JSON.stringify(saved))
      } catch {
        return
      }
    }, SAVE_DELAY_MS)
  })
}
