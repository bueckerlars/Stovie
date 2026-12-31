# ADR-0025: Ingredient catalogue

- Status: accepted
- Date: 2026-12-31

## Decision

- The catalogue is a reviewed file in the repo (`ingredients/data/catalog.tsv`, 668 foods with plural, aliases, a staple flag, the Bring! article and the package size), not a table. A food's id is `uuid5` of its key, so it is the same on every instance.
- On save, a line links to a food only on an exact match after normalisation (case, umlauts, leading words such as "frische"). The fuzzy threshold only feeds suggestions while typing. The typed text never changes.
- The column `bring` names Bring!'s German article for a food, or for its wider kind ("Rote Zwiebel" → "Zwiebeln", "Gouda" → "Käse"), because Bring! shows a picture only for its own articles. It stays empty when Bring! has neither (most spices, seeds, Asian sauces); such a food becomes a custom article. It is never another product. A test checks the column and that the catalogue knows every food Bring! lists, against a copy of Bring!'s list.
- The column `pack` (since 0.4.2) holds the grams in a usual package of dry goods; it is empty for everything else. See [ADR-0028](0028-bring-integration.md).
- Names the catalogue does not know can go to a decision model, set with `DECISION_MODEL_SPECIFICATION`: entries as `google/…`, `openai/…` or `typesafe/…`, with the provider keys of ADR-0004. It chooses among existing foods and never proposes new ones. An answer counts from probability 0.9.
- What the model or the user maps is an `ingredient_alias`, private to the user, with its `source`. Lookup order: the user's own correction, the catalogue, the model.
- Mapping is a worker runner that looks for unlinked names, not an `async_job` event handler, so there is still no outbox.

## Context and consequences

- Differs from spec 3.1a, 5.2, 5.5 and 6, which planned a fuzzy match on save, a generative model that adds foods, an outbox handler and a table. A missing food goes into the file through a pull request.
- A choice question holds at most 254 foods, so the catalogue is asked in parts and the winners once more. One name costs several thousand tokens: a pass takes 10 names of one user, at most once a minute.
- The question carries the ingredient names, and the library writes it into its trace. Its instrumentation is therefore off for decisions; Stovie writes its own span with model and tokens only.
- Ollama has no decision endpoint. No decision model is recommended yet: accuracy was not measured.
- Plan: [plan-ai-stage-4.md](../plan-ai-stage-4.md).
