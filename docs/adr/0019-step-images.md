# ADR-0019: Step images

- Status: accepted
- Date: 2026-12-03

## Context

Each step can have one optional image, shown in the cook view. Versions are immutable and can be restored.

## Decision

- A version stores `step_images`, a list of image ids parallel to `steps` (empty when none). `steps` stays a list of strings, so the API only gained fields.
- The files live in `recipe_images` with `is_step = true`. They are not part of the gallery, the cover or the 10-image limit.
- Step images are never deleted when a step changes, because older versions still point at them.
- `POST /recipes/{id}/step-images` stores a file; `PATCH` with `step_images` attaches it. A `PATCH` that changes `steps` without `step_images` drops the step images.

## Consequences

- Replaced and never-attached images stay on disk (at most 500 per recipe). A cleanup can come later.
- Creating a recipe with step images yields two versions, because the upload needs the recipe to exist.
