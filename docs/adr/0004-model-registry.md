# ADR-0004: LLM access through a ModelRegistry (from 0.3.0)

- Status: accepted
- Date: 2026-11-30

## Decision

A ModelRegistry on Pydantic AI, configured by `MODEL_SPECIFICATION` and `PROVIDER_API_KEY__<PROVIDER>`, validated at startup, with cost tracking in Logfire.

## Context and consequences

Providers change by configuration. The core only sees the `RecipeAssistant` port (spec 5.5).
