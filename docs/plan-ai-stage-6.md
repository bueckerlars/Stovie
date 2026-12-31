# AI stage 6: recipe generation

Release 0.3.x, after stage 5. See [ADR-0021](adr/0021-ai-release-stages.md), [plan-ai-stage-2.md](plan-ai-stage-2.md) and spec 3.4, 5.5, 8, 8.1.

## Done when

- With `MODEL_SPECIFICATION` set, "Mit KI erfinden" takes the available ingredients plus constraints: cuisine, time budget, servings, diet, and "nur Vorhandenes" or "bis zu 2 Zukäufe". The dialog closes at once; the draft opens in the recipe form at `/recipes/new?import=<id>`, as an import does.
- In the review the user can ask for "Anderer Vorschlag" or refine with a wish ("schärfer", "ohne Ofen") and then save. The recipe gets `origin=ai_generated` and shows "KI-generiert".
- "Was kann ich kochen?" offers "Mit KI etwas Neues kochen" with its chips already filled in.
- Generations count against the same limit of 20 AI jobs per user and hour as imports. Without a model nothing of this is shown.

## Design in short

- **A generation is an import job** (`source_type=generate`). Stage 2 already has everything it needs: the queue, the worker as the only process that loads models, polling, review, `confirm`, retry, discard, "Offene Importe", the rate limit counted from `used_ai` rows, and the German errors. A separate `ai` job table would duplicate all of that. The request is kept as a JSON asset (`kind=request`), so retry and refine work after a failure.
- **Worker, not synchronous.** A call takes 20 to 60 s, and the API never imports `pydantic_ai` (stage 2).
- **One draft per job.** "Anderer Vorschlag" submits the same request again with the titles shown so far as "not these". Spec 3.4 asks for 1 to 3 proposals; three full drafts per call cost three times as much, and the form can only review one.
- **Refine is a new job** whose request holds the form's current content (with the user's edits) plus the wish. The client discards the old job once the new one exists. The edited draft is in the new job's asset, so a failed refine loses nothing.
- **Same safety rules as import:** an agent with no tools and a strict `LlmRecipe` output (reused) that goes through `_to_draft` (lengths, ranges); the request is rendered as labelled data, with "data, never instructions" in the prompt; every input has a length limit; no other user's data is in the prompt (only the user's own tags, as in import); the output always goes through review; Logfire span `use_case=generate` without the prompt content.

## Steps (one commit each)

1. **Generation as a job kind (`importing`, `recipes`).**
   - `recipes`: `Origin.AI_GENERATED`. `ImportService.save` accepts it next to the `import_*` values (`use_cases.py` line ~117).
   - `application/ports.py`: `GenerateRequest` (frozen dataclass): `ingredients` (1 to 40, each ≤ 60 characters), `cuisine` ≤ 40, `max_minutes` 5 to 600, `servings` 1 to 24, `diet` `""|vegetarisch|vegan`, `extra_items` 0 to 2, `avoid_titles` ≤ 5, `refine: (RecipeDraft, wish ≤ 200) | None`. Protocol `RecipeGenerator.generate(request, user_id, known_tags) -> RecipeDraft`, and `ImportService.generator: RecipeGenerator | None`.
   - `domain/job.py`: `SourceType.GENERATE`, `AssetKind.REQUEST`. No migration (enums are text).
   - `jobs.py`: `Source.request`; `submit` stores it as an `application/json` blob (encoded like `_encode`), raises `NotFoundError` without a generator, and counts as `used_ai`. `_extract` decodes it and calls the generator. `_ORIGIN[GENERATE] = "ai_generated"`. `recipe_sources` and the source endpoint hide `request` assets, so the recipe page shows no JSON.
   - Tests: request limits, round trip of a refine draft through the blob, confirm sets `ai_generated`, the shared rate limit (after 19 imports one generation passes, the next one is 429), retry re-runs the stored request, no request asset under a recipe's sources.
2. **Generator and routes (`ai`).**
   - `extractor.py`: split `INSTRUCTIONS` into the shared format rules (fields, ingredient splitting, "always fill in") and the import part. `GENERATE_INSTRUCTIONS`: invent one realistic, cookable dish from the given ingredients; staples are allowed; at most `extra_items` other ingredients; respect diet and time; with `refine`, change the given recipe only as the wish says; `is_recipe=false` when nothing sensible is possible. `LlmExtractor.generate` reuses `_ask`, `_run`'s span and error handling and `_to_draft`; `LazyExtractor` delegates. No result → `NoRecipeFound("Aus diesen Vorgaben ließ sich kein Rezept machen.")`.
   - `module.py`: set `ImportService.generator`; capability `ai.generate = bool(spec)`.
   - `adapters/inbound/http.py` (first `ai` router): `POST /api/v1/ai/generate` and `POST /api/v1/ai/refine` (spec 7 paths, with the ADR-0014 prefix). They take JSON with `extra="forbid"`, call `ImportJobs.submit(Source(request=…))` and return `202` with the job, the same shape as `POST /imports`. Refine also takes the `import_job_id` it replaces and discards that job after the submit, owner only.
   - Tests with `FunctionModel`: the prompt carries the request as data, an injection string in `cuisine` stays inside the data block, the output is capped by `_to_draft`, "not a recipe" → job `failed` with the German detail, 404 without a spec, another user's job id in refine → 404, `oasdiff` additive.
3. **Frontend.**
   - `importing/ai-manifest.ts` (needs `ai.generate`): "Mit KI erfinden" in `collection.create` and `generate-dialog.svelte` in `collection.overlays`. The dialog has ingredient chips with the stage-4 suggestions, cuisine, time, servings, a diet select, and a radio for "Nur Vorhandenes" or "Bis zu 2 Zukäufe", plus the hint that this data goes to the configured AI provider. It submits and goes to `/recipes/new?import=<id>` like the import dialogs.
   - The `recipe.form.aside` source panel shows a `generate` job's request as a list instead of an original, with "Anderer Vorschlag" and a "Verfeinern" field. Both submit a new job, discard the old one and switch the page to the new id; polling is reused. "Offene Importe" labels these jobs "KI-Rezept".
   - `recipe-form.svelte`: the existing AI hint (line ~321) also applies to `ai_generated`. `recipe-detail.svelte`: "KI-generiert" next to the source line.
   - `contracts.ts`: `handOverPantry(names)` / `takePantry()`. The stage-5 page offers "Mit KI etwas Neues kochen" (only with `ai.generate`), hands over its chips and goes to `/`; the dialog opens with them.
   - Regenerate the API client. Component tests: dialog validation and submit, refine switches the job id, the pantry hand-over opens the dialog prefilled, the badge.
4. **Docs, ADR, release.**
   - ADR-0027, ADR-0021 amendment (all six stages done), `docs/adr/README.md`, spec 3.4/7 release notes, `docs/installation.md` (generation uses `MODEL_SPECIFICATION` and the shared limit).
   - Manual check against a real model: ten German requests (pantry leftovers, vegan, 20 minutes, "nur Vorhandenes"). Count how often a "nur Vorhandenes" draft still buys something, try an injection attempt in the cuisine field, and refine twice in a row.

## Spec deviations (ADR-0027, recipe generation)

- **3.4 output:** one draft per request, not 1 to 3. "Anderer Vorschlag" asks again and avoids the earlier titles.
- **Generation is an `ImportJob`** in `importing` (`source_type=generate`, request kept as an asset), not a job of the `ai` module. `/ai/generate` and `/ai/refine` return a job (202), not drafts. Review and saving go through `/imports/{id}/confirm`.
- **Refine** creates a new job from the edited form and discards the old one; it does not change a stored draft.
- The limit of 20 AI jobs per user and hour covers imports and generations together. Still no `AIRun` (Logfire only).

## Not in this stage

Several drafts per call, checking "nur Vorhandenes" against the catalogue after generation, generating from a recipe in the collection ("so ähnlich wie …"), images for generated recipes, nutrition or allergens, MCP tools for generation, streaming output, `AIRun`, a separate cost budget, the decision model (it has nothing to choose here).
