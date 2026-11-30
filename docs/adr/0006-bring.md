# ADR-0006: Bring! through bring-api (from 0.4.0)

- Status: accepted
- Date: 2026-11-30

## Decision

Connect directly with the unofficial `bring-api` library, configured in the UI. Home Assistant is only a later option.

## Context and consequences

Full control over lists and items. The API can break, so the library is pinned and sits behind `ShoppingListProvider` (spec 3.6).
