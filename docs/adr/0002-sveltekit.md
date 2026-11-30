# ADR-0002: SvelteKit frontend

- Status: accepted
- Date: 2026-11-30

## Decision

SvelteKit as a SPA with `adapter-static`, served by the backend.

## Context and consequences

One deployment and no Node server at runtime. The frontend talks to the backend through the REST API only.
