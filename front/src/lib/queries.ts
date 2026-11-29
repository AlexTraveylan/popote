export const CACHE_MAX_AGE_MS = 7 * 24 * 60 * 60 * 1000

export const blockingError = <Data, Failure>(query: {
  data: Data | undefined
  error: Failure | null
}): Failure | null => (query.data === undefined ? query.error : null)

export const isFresh = (savedAt: number, now: number): boolean => now - savedAt < CACHE_MAX_AGE_MS
