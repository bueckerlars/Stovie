# ADR-0022: Hand-picked ingredients per step

- Status: accepted
- Date: 2026-12-05

## Context

The cook view guesses a step's ingredients from its text. Word rules cannot cover every recipe, so the owner needs a way to say it.

## Decision

- Optional. A version stores `step_ingredients`, a list parallel to `steps` (empty when nothing is picked). Each entry is `null` (automatic) or `{lines, groups}`: positions in the version's ingredients, and group names whose lines all belong to the step.
- A pick replaces the automatic detection for that step. An empty pick means automatic.
- Versions are immutable, so positions stay valid. A `PATCH` that changes the steps, or the ingredient names, groups or order, without `step_ingredients` drops the picks.

## Consequences

- "This step needs no ingredients" cannot be expressed.
- API and MCP clients that rewrite steps or ingredients lose the picks and get the automatic detection back.
- The JSON-LD export keeps the picks under `x-stovie`.
