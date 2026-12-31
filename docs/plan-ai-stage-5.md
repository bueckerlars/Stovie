# AI stage 5: "Was kann ich kochen?"

Release 0.3.x, after stage 4. See [ADR-0021](adr/0021-ai-release-stages.md), [plan-ai-stage-2.md](plan-ai-stage-2.md), [plan-ai-stage-4.md](plan-ai-stage-4.md) and spec 3.3, 3.1a, 5.2, 5.6, 6, 8.1.

## Done when

- The page "Was kann ich kochen?" takes ingredient chips (typed, pasted as a comma list, or picked from the catalogue suggestions) and optional filters (total time, tags, favourites, "Meine"/"Alle"). It lists recipes ranked by coverage: "8/10 vorhanden, fehlt: Sahne, Thymian".
- Staples (the catalogue's `staple` flag) and lines with the note "optional" count neither as needed nor as missing.
- The search calls no model and renders at once, also without any model configured. 500 recipes answer in < 200 ms (spec 8).
- With `DECISION_MODEL_SPECIFICATION` set, a missing item of a top hit shows "Ersatz: Joghurt" a few seconds later, chosen from the user's own chips. Without it the step is hidden, and nothing waits on it.
- A section "Zutaten-Zuordnung" lists the ingredient names in the user's own recipes with the catalogue entry each one maps to and where that came from (Katalog, KI, eigene). The user can pick another entry or "keine Zuordnung". The change applies to all their recipes at once, and neither the catalogue nor the model overrides it.

## Design in short

- **New module `discovery`** (spec 5.2 "Andockpunkt"). It reads through `recipes.api`, `ingredients.api` and `ai.api` and sits after `ai` in the import order.
- **Matching uses ids, then text.** The user's entries go through `ingredients.api.match_names(entries, user)`. A recipe line with an `ingredient_id` is covered when that id is in the set. A line without an id is covered when its normalised name equals a normalised unmapped entry (stage 4's `normalise`). Lines with the same id count once.
- **Ranking (pure function):** needed = non-staple, non-optional lines. Drop recipes with no covered line or nothing needed. Sort by missing count ascending, then covered count descending, then title. At most 50 results. Missing items show the typed line name.
- **Data access:** one repository query returns the current version's lines for the recipes the viewer may read, with the collection's existing filters (`RecipeQuery`). About 6,000 rows for 500 recipes, ranked in Python. No cache and no index table.
- **Substitutes: a decision-model job the page polls.** The API never loads models (stage 2), so the search enqueues a row in its own small queue table, `discovery_substitution`. The row holds the questions and later the answers. A `discovery` runner in the stage-2 worker (`Module.jobs()`) claims it with the same `UPDATE … RETURNING` and asks all its questions in one `DecisionModel.choose_many` call (stage 4 port). The table follows stage 2's pattern (the table is the queue, one row per request). `import_job` is not reused: it would bring review, confirm and "Offene Importe" semantics that do not apply.
- **Question:** for each missing item of the top 5 hits with 1 to 3 missing items (at most 15 questions): "Which of these can replace <missing> in <title> (<its ingredient lines>)?". The options are the user's mapped entries not already in that recipe (catalogue key, German name as description) plus "none", so at most 41 options, well under 255. Accept at probability ≥ 0.9 (stage 4). An answer outside the options is a trust-boundary failure and counts as "none". The recipe text is untrusted data (public recipes of other users), but the model can only pick an option.
- **No rating.** A yes/no or rubric rating of the hit would only reorder what coverage already ranks, and the user sees the missing list anyway. It is left out.
- **Cost and lifetime:** an identical request (same user, entries and recipe versions, by hash) within the hour reuses its row. At most 30 new requests per user and hour; above that the search returns no `substitutes_id`, silently, and still works. Decision calls are cheap, so this is not the 20-per-hour budget for AI jobs. The runner deletes rows older than a day. The worker runs one job at a time, so a running import can delay substitutes by up to a minute.
- **Corrections are private aliases with a source.** `ingredient_alias` gets `source` (`model` | `user`). Lookup order becomes: user alias, then catalogue, then model alias, so a user alias also fixes a wrong catalogue hit. The stage-4 runner only asks `untried` names, so it never overwrites a correction.

## Steps (one commit each)

1. **Corrections in `ingredients`.**
   - Migration `ingredients_alias_source`: nullable text `source` on `ingredient_alias`; `NULL` reads as `model`.
   - `match_names` checks `user` aliases before the catalogue. `api.py`: `normalise`, `explain(names, owner) -> {name: (key | None, source)}`, `correct(owner, name, catalog_name | None)`, `name_of_key(key)`. An unknown catalogue name raises `ValidationFailed`.
   - Tests: a user alias beats the catalogue and a model alias; `correct(None)` stores "no mapping"; privacy between users; contract suite gains `source`.
2. **Read and relink in `recipes`.**
   - Repository: `lines_for(viewer, query) -> list[(ListItem, version_id, [(ingredient_id, name, note)])]` with the same filters and visibility as `search`; `ingredient_names(owner) -> [(name, count)]` over current versions of owned recipes; `set_ingredient_id(owner, names, id)`.
   - `api.py`: `ingredient_index(actor, query)`, `ingredient_names(actor)` and `relink_name(owner, name)`. The last one re-matches the owner's lines whose normalised name matches, including rows that already have an id (stage 4's backfill only fills `NULL`).
   - Tests: another user's private recipe never appears, filters, relink only for that owner; contract suite (fake and SQLAlchemy).
3. **Module `discovery`: search and mappings.**
   - `domain/ranking.py` (stdlib): `rank(...) -> [Hit(recipe, have, need, missing)]`.
   - `application/use_cases.py`: `find(entries, query, actor)` (1 to 40 entries, each ≤ 60 characters), `mappings(actor, q, only)` (`all|unmapped|model|user`) and `correct(actor, name, catalog_name)`, which calls `ingredients.api.correct` and then `recipes.api.relink_name`.
   - Routes: `POST /api/v1/search/by-ingredients` (spec 7 path with the ADR-0014 prefix) → `{items: [{recipe, have, need, missing}], substitutes_id: null}`; `GET`/`PUT /api/v1/ingredients/mappings`. Capability `discovery.by_ingredients` (always on). `bootstrap/modules.py`, import-linter contracts (`discovery` after `ai`).
   - Tests: ranking table (staple, optional, duplicate id, unmapped text match, tie order), use cases against fakes, `test_discovery_http.py` (limits, `extra="forbid"`, 401, a PUT for a name the user does not have → 404), `oasdiff` additive.
4. **Substitutes (`ai`, `discovery`).**
   - `ai/api.py`: `DecisionModel`, `Question`, and `decision_model() -> DecisionModel | None`, built lazily, so only the worker imports `pydantic_ai`. Capability `discovery.substitutes = bool(decision spec)`.
   - Migration `discovery_create_substitution`: `discovery_substitution(id, user_id, request_hash, status queued|running|done|failed, questions_json, answers_json, created_at)`. Repository with a contract suite (fake and SQLAlchemy).
   - `find` builds the questions from its top hits and enqueues them (dedupe, rate limit, only with a decision model and at least one question) → `substitutes_id`. `GET /api/v1/search/substitutes/{id}` (owner only, other users 404) → `{status, items: [{recipe_id, missing, substitute}]}` with the German names.
   - Runner `substitutes` in `DiscoveryModule.jobs()`: claim, `choose_many`, threshold, store; on a provider error → `failed` (the UI just shows nothing); worker restart → `running` back to `queued`; cleanup after a day. Names and recipe text never reach the logs.
   - Tests against a fake `DecisionModel`: substitute accepted at ≥ 0.9, `null` below, invented key rejected, entries already in the recipe are no option, dedupe, the 31st request gets no id, the search answers the same without a decision spec.
5. **Frontend.**
   - Feature `discovery`: `nav.primary` "Kochen?", route `routes/kochen/+page.svelte` (thin) with `cook-finder.svelte`. It has `ui/chip-input` with the stage-4 suggestions, splitting pasted text at commas and new lines, and a search 600 ms after the last change. Time and tag filters are built from `ui`/`patterns` (features never import each other). Result rows show title, "8/10" and "fehlt: …", link to the recipe, and keep the chips in `sessionStorage` (try/catch).
   - With a `substitutes_id`, poll every 1.5 s for up to 30 s, then show "Sahne (Ersatz: Joghurt)". The order does not change. Nothing is shown when the capability is off or the job fails.
   - `settings.sections`: `mapping-settings.svelte`, a searchable list with filters (Alle, Ohne Zuordnung, Von der KI, Eigene), and a "Ändern" picker (catalogue suggestions + "Keine Zuordnung").
   - Regenerate the API client. Component tests: paste split, empty state, substitutes appear after polling and stay hidden without the capability, correction updates the row.
6. **Accuracy check (manual, before the docs recommend it).**
   - 40 cases from the owner's DB: a recipe, a missing item, a pantry of 10 to 15 items. Half have a known good substitute (Sahne → Crème fraîche, Butter → Öl, Petersilie → Schnittlauch), half have none. Record per decision model the precision of the answers at ≥ 0.9, the share of false substitutes in the "none" cases and the pinned model version in `docs/installation.md`. Under 90 % precision: raise the threshold or keep the step off by default.
7. **Docs, ADR, release.**
   - ADR-0026, `docs/adr/README.md`, ADR-0025 amendment (lookup order), spec 3.3/3.1a release notes, `docs/architecture.md` (`discovery` exists), `docs/installation.md` (recipe titles and lines of the top hits go to the decision provider).
   - Manual check on the owner's `backend/data` DB: ten real pantry lists, the top 5 make sense, a correction moves a recipe, p95 with 500 recipes.

## Spec deviations (ADR-0026, "Was kann ich kochen?")

- **3.3 step 2:** substitutes come from the decision model (`DECISION_MODEL_SPECIFICATION`), chosen only from the user's own entries, not from the generative LLM. There is no rating of the hits. The step runs as a job in the worker and appears after the search.
- **3.3 "eigene Sammlung":** the search covers what the collection shows (own and public recipes), with the "Meine" switch. Lines of other users' recipes keep their owner's mapping, so corrections only change one's own recipes.
- **Amends ADR-0025:** user corrections are private aliases with `source=user` and win over the catalogue. "Optional" lines are not needed.
- **Amends ADR-0023:** `discovery_substitution` is a second table-as-queue next to `import_job`, with its own limit of 30 per hour, outside the 20 AI jobs.
- The mapping routes live in `discovery`, because `ingredients` may not import `recipes`.

## Not in this stage

A rating of hits, substitutes from outside the user's entries, FlavorGraph or embeddings (spec 10a), a pantry stored on the server, staples per user, quantity checks, resetting a correction to automatic, mapping shown in the recipe view, export or MCP, corrections for other users' public recipes, promoting corrections into the seed list, a generic job table.
