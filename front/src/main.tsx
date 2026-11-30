import { QueryClient, QueryClientProvider } from "@tanstack/react-query"
import { StrictMode } from "react"
import { createRoot } from "react-dom/client"

import { App } from "./App"
import { persistCache, restoreCache } from "./api/persist"
import { CACHE_MAX_AGE_MS } from "./lib/queries"
import "./styles.css"

const queryClient = new QueryClient({
  defaultOptions: {
    queries: { staleTime: 15_000, gcTime: CACHE_MAX_AGE_MS, refetchOnWindowFocus: true, retry: 3 },
  },
})

restoreCache(queryClient)
persistCache(queryClient)

if (import.meta.env.PROD && "serviceWorker" in navigator) {
  navigator.serviceWorker.register("/sw.js").catch(() => undefined)
}

const root = document.getElementById("root")
if (root === null) throw new Error("#root introuvable")

createRoot(root).render(
  <StrictMode>
    <QueryClientProvider client={queryClient}>
      <App />
    </QueryClientProvider>
  </StrictMode>,
)
