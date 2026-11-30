# ADR-0008: Separate health process

- Status: accepted
- Date: 2026-11-30

## Decision

A dedicated process on port 8081 serves health endpoints from a cache.

## Context and consequences

Health stays responsive when the API blocks. It needs its own entry point, a supervisor and an import-linter contract (spec 5.6).
