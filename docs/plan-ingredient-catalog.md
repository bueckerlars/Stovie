# Ingredient catalogue (draft, not decided)

A food database the app maps ingredient lines to, for manual and imported recipes. It is spec 3.1a and stage 4 of [ADR-0021](adr/0021-ai-release-stages.md), plus two additions: allergens and nutrition.

## Data

| Source | Use | Licence | Gaps |
|---|---|---|---|
| Own seed list (about 500 foods, in the repo) | names, plural, aliases, staple flag, category, BLS code, `en_key`, allergens, gram weights | MIT | has to be curated and reviewed |
| [BLS 4.0](https://blsdb.de/download), Max Rubner-Institut | nutrients per food, German and English names (7,140 foods) | CC BY 4.0, publisher must be named | no synonyms seen; allergens not found; portion weights and densities not confirmed |
| [USDA FoodData Central](https://fdc.nal.usda.gov/) | cross-check for piece and cup weights | CC0 | English |
| Open Food Facts | not used | ODbL (share-alike) | branded products, not basic foods |

Only the BLS rows the seed list points to are shipped, with their attribution and licence note next to the data and in the UI. The BLS download itself has not been opened yet; checking its columns is the first step of stage A.

## Design

- Module `ingredients` owns the tables `ingredient` and `ingredient_alias`. `recipes` already has the empty column `ingredient_id` and fills it through `ingredients.api` when saving (imports point left only).
- Matching: normalised exact match on name, plural and aliases. No automatic fuzzy matching: a wrong food gives wrong allergens. Fuzzy hits are only suggestions.
- The text the user typed stays. The catalogue offers the correct spelling while typing; it does not overwrite.
- Aliases and foods that users or the model add are private to that user until reviewed into the seed list. Otherwise names from private recipes would show up for others.

## Stages (each releasable)

- **A. Catalogue, no AI.** Seed list, matching on save, backfill of existing recipes, suggestions in the ingredient name field. The AI import gets nothing new to configure and profits from the same matching.
- **B. Unknown ingredients.** One batched model call maps the rest to catalogue entries; results are stored as aliases (ADR-0003).
- **C. Allergens.** The 14 EU allergen groups, curated per seed entry. The app only says "contains", never "free of", and marks a recipe as incomplete while any line is unmapped.
- **D. Nutrition.** Per serving from BLS values. Needs grams: weights per unit and piece ("1 Möhre", "1 EL Öl") in the seed list. Cans and jars vary, so the app shows an estimate and how many lines it covers.

## Spec changes needed

- D lifts the non-goal "Keine Nährwertberechnung".
- C is new.
- The fuzzy threshold of spec 3.1a step 2 becomes suggestion only.
- Accepting this plan gets an ADR (data sources, matching, safety wording).

## To decide

1. Pull stage A ahead of AI stages 2 and 3? Recommended: yes, it needs no worker.
2. Nutrition at all? Recommended: yes, but last, after A shows how many real lines match.
3. Allergens? Recommended: yes, with the wording rule above.
4. Keep the typed text and only suggest spellings? Recommended: yes.
