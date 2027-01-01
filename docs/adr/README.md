# Architecture decision records

One short record per decision. ADR-0001 to ADR-0013 mirror D1 to D13 in [spec section 10](../SPEC.md).
New records start at ADR-0014: copy the shape of an existing one (Decision, Context and consequences).

| ADR | Decision |
|---|---|
| [0001](0001-standalone.md) | Standalone project |
| [0002](0002-sveltekit.md) | SvelteKit frontend |
| [0003](0003-ingredient-normalization.md) | Ingredient normalization: rules plus LLM mapping |
| [0004](0004-model-registry.md) | LLM access through a ModelRegistry (from 0.3.0) |
| [0005](0005-mit-license.md) | MIT license |
| [0006](0006-bring.md) | Bring! through bring-api (from 0.5.0) |
| [0007](0007-auth.md) | Opaque tokens with refresh rotation |
| [0008](0008-health-process.md) | Separate health process |
| [0009](0009-ui-components.md) | shadcn-svelte component system |
| [0010](0010-design-system.md) | Design system Küchentisch |
| [0011](0011-release-scope.md) | Release scope |
| [0012](0012-name.md) | Project name Stovie |
| [0013](0013-modular-monolith.md) | Modular monolith |
| [0014](0014-api-route-prefix.md) | API routes under `/api/v1/` |
| [0015](0015-recipe-data-gaps.md) | Recipe data gaps: favourite, last viewed, note, soft delete, groups |
| [0016](0016-recipe-share-links.md) | Recipe share links: internal and public |
| [0017](0017-recipe-ownership-and-visibility.md) | Recipe ownership and visibility |
| [0018](0018-container-base-image.md) | Container base image: Alpine, flattened and slimmed |
| [0019](0019-step-images.md) | Step images: versioned references, files kept |
| [0020](0020-mcp-server.md) | MCP server with scoped API tokens |
| [0021](0021-ai-release-stages.md) | AI release in stages |
| [0022](0022-step-ingredients.md) | Hand-picked ingredients per step |
| [0023](0023-worker-and-import-jobs.md) | Worker and import jobs |
| [0024](0024-capture-from-phone-and-browser.md) | Capture from phone and browser: share target, Shortcut token, bookmarklet |
| [0025](0025-ingredient-catalogue.md) | Ingredient catalogue |
| [0026](0026-what-can-i-cook.md) | "Was kann ich kochen?" |
| [0027](0027-recipe-generation.md) | Recipe generation |
| [0028](0028-bring-integration.md) | Bring! without a shopping list of our own |
| [0029](0029-passkeys.md) | Passkeys beside the password |
| [0030](0030-ai-usage-limits.md) | Monthly AI limit per user |
