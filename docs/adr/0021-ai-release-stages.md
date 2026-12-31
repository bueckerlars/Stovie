# ADR-0021: AI release in stages

- Status: accepted
- Date: 2026-12-04

## Decision

- The AI scope of spec 0.3.0 ships in six stages, each releasable on its own: (1) model registry, text import, link fallback; (2) worker, import jobs, images and PDF; (3) capture from the phone; (4) ingredient catalogue; (5) "What can I cook?"; (6) recipe generation.
- Stage 1 imports synchronously, like the link import. Jobs and the worker arrive with stage 2.
- `ai` plugs into `importing` through an extension point: `importing` owns the extractor protocols, `ai` registers implementations. `importing` never imports `ai`.
- PWA offline reading is not part of this series.

## Context and consequences

- Spec 3.2 wants every import to be a job. Stage 1 deviates until stage 2.
- Stage 1 does not keep the original text of an import; stage 2 stores it as a `SourceAsset`.
- Amendment 2026-12-04: photo and screenshot import was pulled out of stage 2 and ships synchronously with 0.3.0. The images are not kept. Worker, jobs, PDF, `SourceAsset`, the model capability table and the review beside the original stay in stage 2.
- Amendment 2026-12-04: the model does not transcribe (spec 3.2). It writes the recipe anew, with self-contained steps, and must not add ingredients or change quantities. The source is not kept until stage 2, so the user checks the result before saving.
- Amendment 2026-12-04: photo import takes two model calls: read the images, then understand and write the recipe (with the images, to check the transcript). Text and link import only need the second. The model returns ingredients already split into quantity, unit, name and note; they are not parsed again.
- Amendment 2026-12-14 (stage 2): the model capability table knows only `vision`; spec 5.5 also names `structured_output` and `pdf`, which nothing uses yet. Stage 2 ships without `uncertain` markers, `AIRun`, translation and unit conversion. Worker and jobs: [ADR-0023](0023-worker-and-import-jobs.md).
- Plan for stage 1: [plan-ai-stage-1.md](../plan-ai-stage-1.md). Plan for stage 2: [plan-ai-stage-2.md](../plan-ai-stage-2.md). Stage 3: [ADR-0024](0024-capture-from-phone-and-browser.md), [plan-ai-stage-3.md](../plan-ai-stage-3.md).
- Amendment 2026-12-31: all six stages are built. Stage 4: [ADR-0025](0025-ingredient-catalogue.md). Stage 5: [ADR-0026](0026-what-can-i-cook.md). Stage 6: [ADR-0027](0027-recipe-generation.md).
