# ADR-0028: Bring! without a shopping list of our own

- Status: accepted
- Date: 2026-12-31

## Decision

- The module `shopping` sends the ingredients of a recipe straight to a Bring! list. Stovie stores no shopping list: collecting across recipes and ticking off happen in Bring!.
- Every user connects their own Bring! account. The table `shopping_connection` holds the account, the target list and the password, encrypted with a key derived from `APP_SECRET_KEY`.
- The catalogue names the article ([ADR-0025](0025-ingredient-catalogue.md)). The name from the recipe is added to the specification when the article alone is too general ("Zwiebeln", "2, Rote Zwiebel").
- An entry that is already on the list gets the amount added. Text in it that Stovie cannot read stays as it is. If there is nothing to add, the entry is not written at all.
- Since 0.4.2: dry goods sold in packages (flour, sugar, rice, pasta …; column `pack` of the catalogue) go to the list without an amount as long as the recipe needs no more than one usual package. 450 g is what you cook with, not what you buy.
- Since 0.4.2: flour is told apart by its type, read from the name or the note ("Mehl", "Type 550"). "Weizenmehl" is just "Mehl". Flour without a type goes with any type on the list; a different type is a separate entry.

## Context and consequences

- Differs from spec 3.6: no `/shopping-lists` and no tables for them, connections per user instead of per household, no switches for amounts and duplicates, no cached access token.
- `bring-api` ([ADR-0006](0006-bring.md)) knows only email and password. Accounts that sign in with Google or Apple need a password first.
- Each use logs in again, because the library needs a full login to translate article names anyway. The adapter always speaks German to it, whatever language the list is set to.
- A failed write may have arrived. The app says so and never repeats it by itself, because the amounts would be added twice.
- Two recipes that need more than one package only together go unnoticed, because the list shows no amount. Rounding up to packages was rejected: 450 g twice would become 2 kg.
- Bring! has no locking: if someone changes the same entry between our read and write, the later write wins.
- With a new `APP_SECRET_KEY` the users have to connect again.
- The API process makes these calls itself; nothing goes through the worker.
- Plan: [plan-bring.md](../plan-bring.md).
