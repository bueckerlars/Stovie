# ADR-0027: Recipe generation

- Status: accepted
- Date: 2026-12-31

## Decision

- A generated recipe is an import job of `importing` (`source_type=generate`). The request is kept as a file of the job, so a failed job can be retried. `POST /ai/generate` and `/ai/refine` answer with a job; review and saving use `/imports/{id}` like an import.
- One draft per request. "Anderer Vorschlag" asks again and names the titles already seen.
- "Verfeinern" sends the recipe as edited in the form with a wish. Once the new draft is ready, the old one is hidden from "Offene Importe"; it is deleted when the new one is saved, as it may still be open in a form. Discarding the new one brings it back. If the model fails, the user goes back to it. Note and source are the user's and carried over unchanged.
- Generations and imports share the limit of 20 AI jobs per user and hour. Uses are counted in `import_ai_use`, apart from the jobs, so replacing or discarding a job does not free the limit. A retry counts again; a link counts only if its page needs the model.
- Typed text reaches the model only as values of one JSON object. The request is never shown with a saved recipe, because it is no original.
- Saved recipes carry `origin=ai_generated` and are marked "KI-generiert".

## Context and consequences

- Differs from spec 3.4 (1 to 3 drafts) and 5.5 (`AIRun`, still not built).
- A refinement sends the recipe, the wish, the diet and the time, but not the ingredients at home. With them, a check against `gemini-3.5-flash-lite` put an ingredient back that an earlier wish had removed in 10 of 10 runs; without them in none.
- The model is asked to keep to "Nur Vorhandenes" and the diet, but nothing checks it. In the same check it sometimes added onion or broth, and "Anderer Vorschlag" often returned a close variation when only a few ingredients were given. The form says that the recipe is invented and must be checked.
- Plan: [plan-ai-stage-6.md](../plan-ai-stage-6.md).
