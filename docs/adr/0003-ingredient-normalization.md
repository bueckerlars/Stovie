# ADR-0003: Ingredient normalization: rules plus LLM mapping

- Status: accepted
- Date: 2026-11-30

## Decision

A rule-based parser and catalogue lookup run first. Only unknown or uncertain lines go to an LLM, batched, and results are learned as aliases. Embeddings may come later.

## Context and consequences

0.1.0 ships the parser only. The catalogue and LLM fallback arrive in 0.3.0 (spec 3.1a).
