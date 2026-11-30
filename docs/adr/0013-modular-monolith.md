# ADR-0013: Modular monolith

- Status: accepted
- Date: 2026-11-30

## Decision

One hexagon per domain module. Modules meet only through `api.py`, events and extension points. Dependencies point from newer to older modules. The frontend uses feature manifests and slots, with `/api/v1` and OpenAPI as the contract.

## Context and consequences

New releases arrive as new modules. The boundaries are enforced in CI (spec 5.2).
