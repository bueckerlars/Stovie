# AI stage 4: ingredient catalogue

Release 0.3.x, after stage 3. See [ADR-0021](adr/0021-ai-release-stages.md), [ADR-0003](adr/0003-ingredient-normalization.md), the draft [plan-ingredient-catalog.md](plan-ingredient-catalog.md) (stages A and B) and spec 3.1, 3.1a, 3.3, 6.

## Done when

- Saving a recipe (form, import, MCP, restore, duplicate) sets `recipe_ingredient.ingredient_id` for every line whose name matches the catalogue after normalisation. The text the user typed is never changed.
- Recipes saved before the upgrade get their ids without any user action.
- Typing in the ingredient name field offers up to 8 catalogue spellings, typos included ("Zuchini" → "Zucchini"). Nothing changes unless the user picks one.
- With `DECISION_MODEL_SPECIFICATION` set, a decision model maps the names that are still unmapped in the background, in batches. Each name is asked at most once per user, and the answers are stored as that user's private aliases. Without it there is no model call of any kind (no generative fallback), unknown names stay unmapped, and A works the same.
- On the owner's database, at least 90 % of the ingredient lines in current versions are mapped (measured with the coverage script).

## Design in short

- **The catalogue is a file, not a table.** `ingredients/data/catalog.tsv` is versioned in the repo and loaded into memory at start (about 500 rows, a few hundred KB). A row has `key` (= spec `en_key`, snake_case, never renamed), `name`, `plural`, `aliases` (`|`-separated, German and English) and `staple`. `ingredient_id = uuid5(NAMESPACE, key)` is stable without a sync step. Rows are never deleted, only merged by turning the old key into an alias.
- **Matching is exact after normalisation:** lower case, `ä→ae`, `ß→ss`, whitespace collapsed, a short list of leading words dropped (`frisch`, `getrocknet`, `gemahlen`, `TK`, `Bio`). Then the name, plural and aliases are looked up, followed by the user's private aliases. No fuzzy matching on save. Ambiguous aliases are rejected by a test on the seed file.
- **Fuzzy matching only suggests:** prefix and substring hits first, then `difflib.get_close_matches` (stdlib, cutoff 0.75; no `rapidfuzz`). Suggestions come only from the seed file, so they never show another user's alias.
- **B uses a decision model, not a generative call.** Pydantic AI (2.78.0, already in `uv.lock`) turns an agent with `output_type=Choices(...) | None` into a choice question with a "none of these" option and returns the probabilities in `provider_details['probabilities']` ([docs](https://pydantic.dev/docs/ai/models/decision/)). The supported model strings are `google-decisions:…`, `openai-decisions:…` and `typesafe:…`; the last needs the `pydantic-ai-slim[typesafe]` extra. Ollama decision models allow only 26 options and are documented as unsupported.
- **255 options per question.** The catalogue is split into fixed parts of at most 250 rows (two for about 500 rows), and each option is the `key` with the German name as its description. For each name the worker asks one question per part, then a final question among the winners of the parts plus "none". A part whose answer is "none" sends no winner; a part winner goes to the final question whatever its probability (the 0.9 threshold applies only to the final answer); no winners at all stores `null` without a final question. All questions for up to 50 names go into one batched request per round; that stays within every vendor's batch limit, OpenAI's included. The model can only choose an existing key, so it never creates an entry. Not difflib top-N: that misses synonyms such as Möhre → carrot.
- **Accept at probability ≥ 0.9**, otherwise store `null`. A `null` is stored too, so a name is asked only once. The threshold is model-specific, so the docs pin the model version it was measured on.
- **B needs no queue and no outbox.** An `ai` job runner in the stage-2 worker scans for unmapped names at most once a minute: the names in current versions with no `ingredient_id` and no alias row for their owner. The work state is the data itself, so nothing needs to enqueue anything.
- No BLS data and no allergen or weight columns. A and B need none of them, and the BLS columns are unverified (draft stages C and D).

## Steps (one commit each)

1. **Catalogue and matching (`ingredients`, no database).**
   - `domain/catalog.py` (stdlib): `normalise`, `Catalog(rows)` with `match(name) -> key | None` and `suggest(q, limit) -> list[str]`. `adapters/outbound/seed.py` parses the TSV, and `IngredientsModule.register` provides the `Catalog`.
   - `api.py`: `match_names(names, owner_id) -> dict[str, UUID | None]`, `suggest(q)`, `is_staple(id)`, `name_of(id)` (stage 5 needs the last two).
   - `backend/scripts/ingredient_coverage.py <db>`: share of mapped lines and the 200 most frequent unmapped names. This is the curation tool.
   - A seed of about 30 rows, enough for the tests. Tests: normalisation, plural, aliases, dropped words, no fuzzy hit on match, suggest order, seed integrity (unique keys, no alias that collides after normalisation, a known staple set present).
2. **Seed list, first version (data only).**
   - About 500 rows (spec 3.1a). Curation: run the coverage script on the owner's `backend/data` DB to get the names actually in use; add common German basics (vegetables, dairy, flours, spices, staples per spec 3.3); a model drafts the rows offline; the owner reviews the TSV diff line by line in the PR.
   - Staples: salt, pepper, oil, water, sugar, and whatever else the owner marks. The PR description records the coverage figure.
3. **Matching on save (`recipes`).**
   - `IngredientLine.ingredient_id: UUID | None = None` (additive). `RecipeService.create/update/restore/duplicate` fills it through `ingredients.api.match_names(names, owner)` before writing; `persistence.py` writes the existing column (it is already in migration `b195276d2d27`, so no migration).
   - Not in the API response or the export yet: nothing reads it.
   - Tests: use cases with the fake repository; the typed text stays as given; unmatched names stay `None`.
4. **Backfill in the worker (`recipes`).**
   - `recipes/api.py`: `relink_ingredients(owner_id | None) -> int` fills the rows where `ingredient_id IS NULL`, in batches of 500, grouped by owner.
   - `RecipesModule.jobs()` returns `link_ingredients`. It runs once after each worker start (the seed only changes with a release, and a release means a restart), returns `True` while rows are left, and stays idle afterwards.
   - Tests: backfill fills only `NULL` rows, is idempotent, and works per owner.
5. **Name suggestions (API and frontend).**
   - `GET /api/v1/ingredients/suggest?q=&limit=8`: login required, `q` up to 100 characters, returns `{items: [name]}`.
   - Move the listbox and its keyboard handling out of `ui/chip-input` into a shared piece, and give `ui/input` an optional `suggestions` prop. Enter keeps the typed text unless a row is highlighted (as in chip-input).
   - `ingredient-editor.svelte`: the name field fetches suggestions after a 150 ms pause. Regenerate the API client. Tests: endpoint, `Input` keyboard and click, editor.
6. **Private aliases (`ingredients`, `recipes`).**
   - Migration `ingredients_create_alias`: `ingredient_alias(id, user_id, alias_norm, ingredient_id NULL, created_at)`, unique `(user_id, alias_norm)`. `null` means "the model found no match". This is the module's first table, so it gets its first repository and a contract suite (fake and SQLAlchemy).
   - `ingredients/api.py`: `untried(names, owner_id)` and `learn(owner_id, {name: key | None})`. `match_names` reads the owner's aliases.
   - `recipes/api.py`: `unmapped_names(limit) -> list[(owner_id, name)]` from current versions.
   - Tests: aliases, `untried`, privacy (user A's alias does not map user B's line), repository contract suite.
7. **Decision model configuration and port (`ai`).**
   - Setting `DECISION_MODEL_SPECIFICATION`: same format, resolution and fail-fast messages as `MODEL_SPECIFICATION` (`check_specification` without importing `pydantic_ai`, `build_model` in the worker only). Reuses `PROVIDER_API_KEY__<P>` and `PROVIDER_BASE_URL__<P>`. Optional extra `typesafe`.
   - Port `DecisionModel.choose_many(questions) -> list[(key | None, probability)]` in `ai`, adapter `adapters/outbound/decision.py` built on Pydantic AI only (no raw vendor SDK). A question with more than 255 options is a programming error and raises.
   - Tests: resolution and error messages, no spec means no port, the 255-option guard; the adapter is tested with a fake that returns probabilities (no network in CI).
8. **Mapping runner (`ai`).**
   - `ai/application/ingredient_mapping.py`: split the catalogue into parts, build the per-part questions and the final question, apply the 0.9 threshold. An answer whose key is not in the catalogue is a trust-boundary failure and is stored as `null`. Names are data and never reach the logs.
   - Runner `map_ingredients` in `AiModule.jobs()`, only when the decision spec is set: one owner and up to 50 names per pass, at most one pass a minute, then `learn` and `relink_ingredients(owner)`. On a provider error nothing is stored, and the names are tried again on the next pass.
   - Tests against a fake `DecisionModel`: synonym found through the part winner and the final question; below 0.9 stores `null`; `null` is not asked again; an invented key is rejected; a catalogue of 501 rows makes three parts.
9. **Accuracy check (manual, before the docs recommend it).**
   - Run the 200 most frequent unmapped names from the coverage script through each decision model you have access to, and record precision, recall at ≥ 0.9 and the pinned model version in `docs/installation.md`. German support is undocumented by all vendors; the installation docs recommend a model only if this check passes.
10. **Docs, ADR, release.**
   - ADR-0025, ADR-0021 amendment, a note in ADR-0023 (the outbox did not come in stage 4), `docs/adr/README.md`, spec 3.1, 3.1a, 5.5 and 6 release notes. `.env.example` and `docs/installation.md` get `DECISION_MODEL_SPECIFICATION`, with the note that only ingredient names, never recipes, of all recipes are sent to the decision provider, and that Ollama is not supported.
   - Manual check: coverage script before and after B on the owner's DB, plus a spot check of 50 aliases.

## Spec deviations (ADR-0025, ingredient catalogue)

- **3.1a step 2:** the fuzzy threshold only produces suggestions; the match on save is exact after normalisation. Spellings are only suggested, and the typed name stays.
- **3.1a step 3:** the fallback is a decision model (`DECISION_MODEL_SPECIFICATION`), not the generative LLM, and there is no generative fallback. It chooses only among existing entries and proposes no new ones; a missing food goes into the seed list through a reviewed PR. Choice questions hold at most 255 options, so the catalogue is asked in fixed parts of ≤ 250 plus a final question among the winners. An answer is accepted at probability ≥ 0.9, measured on a pinned model version. Ollama is unsupported (26 options).
- **Spec 5.5:** a second model specification, `DECISION_MODEL_SPECIFICATION`, with the same rules and the same provider keys.
- **Spec 6 `Ingredient`:** the catalogue is a repo file with `id = uuid5(key)`, not a table. Aliases added by the model live in `ingredient_alias`, private per user.
- **Spec 5.2:** mapping does not run as an outbox `async_job` handler after `RecipeVersionCreated`. A worker runner scans for unmapped names instead. The outbox moves to the first stage that needs one.
- **Spec 3.2 pipeline:** normalisation happens when the recipe is saved, not before the review.

## Not in this stage

Allergens and nutrition (draft C and D, spec non-goal stays), BLS and USDA data, gram weights, categories, user-made aliases or foods, a UI to correct or review aliases (stage 5), a generative fallback for unknown names, Ollama decision models, promoting private aliases into the seed list (manual PR), `ingredient_id` in the API, export or MCP, a "mapped" marker in the UI, embeddings, outbox and `async_job` handlers, `AIRun`.
