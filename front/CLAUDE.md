# CLAUDE.md - front (Popote)

Front React de Popote (le back-end et sa doc sont dans `../back/docs`, les règles métier dans
`../docs/fonctionnement.md`, les règles du monorepo dans `../CLAUDE.md`).

## Commands

- Install: `npm.cmd ci`
- Dev: `npm.cmd run dev` (ou `..\scripts\start.ps1 -Dev` pour API + front) (proxy `/api` vers `VITE_API_PROXY_TARGET`)
- Validate (à faire passer avant chaque commit): `npm run validate`
- Smoke test de l'API: `npm run smoke`

## Structure

| Dossier                   | Rôle                                                                                                                    |
| ------------------------- | ----------------------------------------------------------------------------------------------------------------------- |
| `src/api/schemas.ts`      | Schémas Effect `Schema` miroirs des modèles Pydantic du back (source de vérité : réponses de l'API)                     |
| `src/api/client.ts`       | Client HTTP en `Effect` (`ApiError` taggée, décodage des réponses), `runApi` pour TanStack Query                        |
| `src/api/hooks.ts`        | Hooks `useQuery` ; `useApiMutation` invalide tout le cache après une écriture                                           |
| `src/state/AppContext.ts` | Membre courant (localStorage via `lib/member.ts`), jour du jour, toasts                                                 |
| `src/pages/*`             | Aujourd'hui, Recettes, Stock, Courses (navigation par `#hash`)                                                          |
| `src/components/*`        | Feuilles modales (recette, nouvelle recette), `useCookToday`, `SwipeToDelete`, formulaire de recette, petits composants |
| `src/styles.css`          | Tokens de couleur (clair/sombre) et styles, mobile d'abord                                                              |

## Conventions

- Toute réponse de l'API passe par un schéma Effect ; ajouter le champ au schéma quand le back évolue.
- Pas de logique métier côté front : classement, disponibilité et décomptes viennent de l'API.
- Textes de l'interface en français, du point de vue de l'utilisateur.
- Tests Vitest à côté du code (`*.spec.ts`) pour les fonctions pures de `src/lib`.
