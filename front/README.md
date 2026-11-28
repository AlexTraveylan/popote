# Popote — front

Interface de [Popote](../README.md) pensée pour le téléphone : recettes faisables avec le stock, « j'ai cuisiné ça »,
idée de recette par ChatGPT, j'aime / j'aime pas, stock avec la case « bientôt plus », courses et mémoire du foyer.

- React 19 · TypeScript · Vite · TanStack Query
- [Effect](https://effect.website) : client HTTP typé (`Effect` + `Schema` pour valider chaque réponse de l'API)
- Outillage : npm, ESLint, Prettier, Vitest, tsx

## Lancer

Le plus simple, depuis la racine du dépôt : `scripts\start.ps1` (API + front construit) ou `scripts\start.ps1 -Dev`
(serveur de développement avec rechargement à chaud).

Seul (API déjà lancée sur le port 8000) :

```powershell
npm.cmd ci
npm.cmd run dev        # http://localhost:5173, accessible sur le réseau local (téléphone)
```

`vite` (dev) comme `vite preview` (build) relaient `/api` vers l'API (`VITE_API_PROXY_TARGET`, défaut
`http://127.0.0.1:8000`) : le téléphone n'a besoin que de l'adresse du front.

## Vérifier

```powershell
npm.cmd run validate   # prettier, eslint, tsc, vitest
npm.cmd run build      # tsc + vite build dans dist/
npm.cmd run smoke      # tsx : interroge l'API en marche
```
