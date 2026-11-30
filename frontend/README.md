# Stovie frontend

SvelteKit (Svelte 5, TypeScript) SPA with `adapter-static`. The backend serves `build/`. Spec: `docs/SPEC.md` 5.4 and 5.4a.

```sh
npm install
npm run dev                # http://localhost:5173, proxies /api to http://127.0.0.1:8000
npm run build              # static SPA in build/
npm run check              # svelte-check (types)
npm run lint               # prettier --check + eslint (import boundaries, component rules)
npm run test -- --run      # vitest + Testing Library + axe
npm run storybook          # component catalogue on :6006 (light/dark toggle in the toolbar)
npm run format             # prettier --write
```

## Layout and rules

```
src/routes/                 pages: compose components and load data. No raw button/input/a/img, no style=, no <style>.
src/lib/features/<name>/    feature blocks + manifest.ts (only ui + patterns). Never import another feature.
src/lib/features/*.ts       framework: registry, features list, Slot, capabilities.
src/lib/components/patterns/ generic composites (AppShell, PageHeader, ConfirmDialog ...)
src/lib/components/ui/      primitives, one folder each with index.ts and a stories file
src/lib/api/                fetch client, one namespace per backend module
src/lib/styles/             tokens.css (the only place with colour values), app.css
```

Direction: routes -> features -> patterns -> ui -> styles. ESLint enforces it.

## Adding things

- **Primitive:** `src/lib/components/ui/<name>/<name>.svelte` + `index.ts` + `<name>.stories.svelte` (+ a test if it has behaviour). Variants via `tailwind-variants`, merge classes with `cn()`. Icons only through `Icon`: add the Lucide import to `ui/icon/icons.ts`.
- **Feature:** `src/lib/features/<name>/manifest.ts` with `defineFeature({ id, requires, routes, nav, slots })`, then add it to `src/lib/features/features.ts`. `requires` is a capability id from `/api/v1/system/capabilities`.
- **Slot contribution:** `slots: { 'recipe.detail.tabs': [{ label, order, component }] }`. A page renders `<Slot id="recipe.detail.tabs" props={{ recipe }} />`. New slot ids go into `SlotId` in `registry.ts`.
- **API namespace:** `src/lib/api/<module>.ts` exporting `export const recipes = { list: () => client.request<...>('/recipes/') }`, then add it to the `api` object in `api/index.ts`.
- **Tokens:** edit `src/lib/styles/tokens.css` only.
