# ADR-0016: Recipe share links

- Status: accepted (amended by ADR-0017: no edit permission, owner-only management)
- Date: 2026-12-01

## Decision

- A recipe can have any number of **share links** (table `recipe_shares`, owned by `recipes`). Each has a `kind`, an optional label and expiry, and can be revoked.
- `kind` is `internal` (opening needs a login on this instance; any logged-in user can then read the recipe, even a private one) or `public` (anyone with the link, no login).
- Links are **view-only**. An earlier draft had a `permission` (`view` or `edit`); it was removed by ADR-0017 (only the owner edits), together with the column `recipe_shares.permission`. Anonymous writes do not exist.
- The slug is random by default (`secrets.token_urlsafe(16)`). A custom slug matches `^[a-z0-9](?:[a-z0-9-]{1,62}[a-z0-9])$`, must not be a reserved word (paths the SPA or API own) and is unique across all links including revoked ones, so a slug is never reused.
- Resolving is `GET /api/v1/shares/{slug}` on a `PublicRouter` with an optional actor (`platform.http.auth.optional_actor`, overridden by identity). Unknown, revoked, expired and deleted-recipe slugs give the same 404. An `internal` link without a login gives 401 `login_required`.
- Guests get a read-only projection: no recipe id, no note (the note is only shown to the owner). Share views never update `last_viewed_at`. Images are served under `/api/v1/shares/{slug}/media/{image_id}` only if they belong to that recipe.
- All `/shares/*` responses carry `X-Robots-Tag: noindex, nofollow`, `Referrer-Policy: no-referrer` and `Cache-Control: private, no-store`. Guest requests are rate limited per client address (120 per 15 minutes) to blunt slug guessing.

## Context and consequences

SPEC section 4 said "no public sharing". A household still wants to send one recipe to a friend or a relative without creating an account for them. This ADR supersedes that line for **read-only public links**; community features (public profiles, feeds, ratings) and anonymous editing stay out of scope.

- Public links are the only unauthenticated read path to recipe content. Their reach is limited to one recipe per slug, with unguessable slugs by default. Custom slugs are guessable by design, which is why unknown slugs are indistinguishable from revoked ones and guests are rate limited.
- The guest limiter is in memory and per process (a `shortcut:` in the code); it resets on restart and does not span several API workers. Replace it with a shared store if the API ever runs with more than one process.
- Revoked links stay in the table (they keep their slug reserved and show in the management list), so there is no hard delete of a link in 0.1.0.
- The security headers middleware keeps a header a route already set, so share routes can send a stricter `Referrer-Policy` than the platform default.
- Identity's `api.py` gains `OptionalActor` and `ClientIp` for public routes of other modules.
