# ADR-0026: "Was kann ich kochen?"

- Status: accepted
- Date: 2026-12-31

## Decision

- The module `discovery` ranks the readable recipes by how much of each the typed ingredients cover. Staples do not count. This works without any model.
- With `DECISION_MODEL_SPECIFICATION`, the worker looks for substitutes for what the top hits lack, chosen only from the ingredients the user typed. They appear after the hits. If that fails, the page stays as it is.
- `discovery_substitution` is a second table used as a queue next to `import_job` (amends ADR-0023), with its own limit of 30 per user and hour.
- "Haushalt & Konto" lists what each ingredient name of the user's own recipes maps to, and lets the user correct it. A correction is private and wins over the catalogue.

## Context and consequences

- Differs from spec 3.3: a decision model instead of the generative one, and no rating of the hits.
- The search covers what the collection shows, own and public recipes. Lines of other users' recipes keep their owner's mapping.
- For substitutes, titles and ingredient lines of the top hits go to the provider, including public recipes of other users.
- The mapping routes live in `discovery` because `ingredients` may not import `recipes`. They return the whole list; the page filters it.
- 500 recipes with 12 lines each take about 140 ms to search.
- Plan: [plan-ai-stage-5.md](../plan-ai-stage-5.md).
