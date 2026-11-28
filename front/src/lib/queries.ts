export const blockingError = <Data, Failure>(query: {
  data: Data | undefined
  error: Failure | null
}): Failure | null => (query.data === undefined ? query.error : null)
