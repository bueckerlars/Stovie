# Bring! integration

Decided 2026-12-31, not started. Spec 3.6, [ADR-0006](adr/0006-bring.md).

**Starts when** the `bring` column of the ingredient catalogue (branch `feat/bring-articles`) is on `main`. Then rebase `feat/bring` onto `main`. Stages 5 and 6 are not needed. The release number is set at release time.

## Done when

- A signed-in user connects their own Bring! account in the settings and picks a target list.
- "Auf Einkaufsliste" on a recipe opens a dialog with all ingredients at the servings currently shown. The user deselects lines and sends the rest to that list.
- An article that is already on the Bring! list with the same added name keeps its text and gets the new amount added.
- Without a connection, or when Bring! fails, the ingredients can still be copied as text.

## Decisions

| Topic | Decision |
|---|---|
| Scope | Send directly. Stovie stores no shopping list; collecting across recipes and ticking off happen in Bring! |
| Account | One connection per user, not per household. No admin rights needed |
| Login | Email and password only. `bring-api` has no Google or Apple login. The setup form links to <https://web.getbring.com/app/settings/resetpassword> for accounts without a password |
| Target list | Chosen in the settings only. The dialog names it. If it was deleted in Bring!, the error links to the settings |
| Button | Icon button in the recipe header, slot `recipe.detail.actions`. Always visible, also without a connection |
| Servings | Those shown on the page. No stepper in the dialog |
| Staples | Shown but deselected (`Food.staple`). No per-user setting |
| Preparation notes | Not sent ("fein gehackt") |
| Failed send | Never repeated automatically, because the amounts could be added twice |

## Article, specification and merging

- Names are looked up with `ingredients.api.explain(names, sender)` when the dialog opens, so stored ids are not needed and public recipes of other users work too.
- **Article:** the typed name if it is itself a Bring! article ("Basmatireis"), otherwise `Food.bring`: Bring!'s article for the food or its wider kind ("Rote Zwiebel" → "Zwiebeln", "Gouda" → "Käse"). If that is empty, the catalogue's plural, or its name when it has no plural. An unknown ingredient keeps the typed name. Bring! shows a picture only for its own article names: 534 of the 668 catalogue foods have one, the rest arrive as custom articles.
- **Specification:** the amount, plus the typed name unless that is the singular or plural of the article: "Zwiebel" → "Zwiebeln" / "2"; "Rote Zwiebel" → "Zwiebeln" / "2, Rote Zwiebel"; "Mehl Type 550" → "Mehl" / "500 g, Mehl Type 550". The article alone can be too general in the shop.
- **Same article twice** (within the recipe, or already on the list): merge only when the added name is equal. Add amounts when the unit is equal; g/kg and ml/l count as the same unit. Otherwise append: "500 g + 2 EL". Text Stovie cannot read stays: "Bio + 200 g". Ranges add both ends. With a different added name, create a separate entry with its own new `uuid`, so that Gouda and Emmentaler can be ticked off one by one; without a `uuid`, `bring-api` overwrites the existing entry.
- Articles on the Bring! list are matched through the catalogue as well. Only items still to buy count, not the "recently used" ones. An update sends the existing item's `uuid`.

## Design

- **Module `shopping`**, last in the import order. Port `ShoppingListProvider` (`lists`, `items`, `save`), adapter `adapters/outbound/bring.py`. The merge rules are pure functions in `domain`.
- **Table `shopping_connection`**, one row per user: `user_id`, `provider`, `email`, `secret_encrypted`, `list_id`, `list_name`. Additive migration.
- **Password:** Fernet, key derived from `APP_SECRET_KEY`. `cryptography` becomes a direct dependency. It is never returned to the frontend or logged. If the key changes, the user has to connect again; say so in `docs/backup.md`. Deactivating a user deletes their connection (`UserDeactivated`).
- **Login on every use.** No token cache: `bring-api` needs a full login anyway to load the list's language and article names.
- **`bring-api` is pinned** (1.2.0 when checked; pulls in `aiohttp`, `orjson`, `mashumaro`, `paho-mqtt`). `BringMissingFieldException` does not inherit from `BringException`, and an unsupported list language raises `ValueError`; the adapter has to map both. Set a total timeout.
- **Capability** `shopping`, off with `STOVIE_MODULES__DISABLED=shopping`.

```
GET    /api/v1/integrations/bring         connected, email, list; never the password
POST   /api/v1/integrations/bring/test    email + password → lists
GET    /api/v1/integrations/bring/lists   lists of the stored account
PUT    /api/v1/integrations/bring         store the connection, or change only the list
DELETE /api/v1/integrations/bring         disconnect
POST   /api/v1/shopping/preview           displayed lines → articles, specifications, staple flag
POST   /api/v1/shopping/send              selected articles → merged into the list
```

`test` needs a rate limit like the login, otherwise it can be used to guess Bring! passwords.

## Steps

1. `shopping` domain: article, specification and merge rules, with unit tests.
2. Connection: table, encryption, port, fake, Bring! adapter, endpoints. Contract suite for the port; the adapter runs against a fake HTTP server.
3. Preview and send.
4. Frontend: feature `shopping` with the settings section and the dialog, built from existing components. Regenerate the API client.
5. ADR for the deviations below, spec 3.6 and 9, `architecture.md`, import-linter contracts, installation and backup docs.
6. Manual check with a real account: run the app from the worktree with its own database. The owner connects the account themselves, with a test list.

## Spec deviations

No internal shopping list, so no `ShoppingList` tables, no merging across recipes before sending and no `/shopping-lists` routes. Connections are per user, not managed by the admin. No switch for amounts or duplicates. No token cache.

## Not included

Editing amounts or adding entries in the dialog, sending from the cook view or shared links, an MCP tool, Bring! in the health check, other providers.
