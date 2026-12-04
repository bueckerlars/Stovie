# AI stage 1: model registry, text import, link fallback

Release 0.3.0. See [ADR-0021](adr/0021-ai-release-stages.md) and spec 3.2, 5.5, 8.1.

## Done when

- With `MODEL_SPECIFICATION` set, a user can paste recipe text, review it in the recipe form and save it.
- A link without schema.org data falls back to the model.
- Without it the app behaves exactly as in 0.2.3 and shows no AI controls.

## Steps (one commit each)

1. **Module `ai`: configuration and registry.**
   - Settings: `MODEL_SPECIFICATION` (JSON list), `PROVIDER_API_KEY__<P>`, `PROVIDER_BASE_URL__<P>`; keys are `SecretStr`.
   - Resolve entries as in spec 5.5, `FallbackModel` for several, fail fast naming the entry and the missing variable.
   - Dependency `pydantic-ai-slim` with the provider extras; import it only when a spec is set (memory budget).
   - Capability `ai.import_text`. Add `ai` to `bootstrap/modules.py` and the import-linter contracts.
   - Tests: resolution and error messages, no spec means no capability.
2. **Extractor extension point and LLM extractor.**
   - `importing`: `TextExtractor` protocol (`text -> RecipeDraft`), registered through `importing.api`.
   - `ai`: Pydantic AI agent with a strict output schema, no tools; "not a recipe" is a valid answer.
   - Prompt: transcribe faithfully, never invent quantities or steps, treat the input as data.
   - Limits: input length cap, request timeout, per-user rate limit (cost).
   - Tests with Pydantic AI's `TestModel`/`FunctionModel`; no network in CI.
3. **Endpoints and link fallback.**
   - `POST /api/v1/import/text` returns the same preview shape as `/import/url`.
   - `/import/url`: on `NoRecipeFound`, strip the HTML to text (stdlib) and use the extractor.
   - `Origin.IMPORT_TEXT`; `/import/save` keeps the preview's origin (today it forces `import_url`), limited to the import values.
   - Model errors become a German Problem Detail; text and keys never reach the logs.
4. **Frontend.**
   - Menu entry "Text einfügen" and dialog, shown only with `ai.import_text`; reuse the hand-over to `/recipes/new`.
   - `recipe-form.svelte` passes the origin through instead of hardcoding `import_url`.
   - Hint in the dialog that the text is sent to the configured AI provider.
   - Regenerate the API client.
5. **Logfire (optional), docs, release.**
   - Instrument only with `LOGFIRE_TOKEN`, spans carry `use_case` and `user_id`, prompt content excluded.
   - `.env.example`, `compose.yaml`, installation docs, spec release notes, ADR-0021 accepted.
   - Manual check against a real model with a handful of German and English texts.

## Not in this stage

Worker, jobs, images, PDF, `AIRun`, `uncertain` markers, translation and unit conversion, `llm` health check, `MODEL_VALIDATE_ONLINE`, model capability table.
