# ADR-0009: shadcn-svelte component system

- Status: accepted
- Date: 2026-11-30

## Decision

shadcn-svelte (Bits UI, Tailwind v4). UI is built only from reusable components; missing primitives are built first. ESLint enforces this.

## Context and consequences

Component source lives in the repo and can be adapted. Pages carry no one-off markup or styling (spec 5.4a).
