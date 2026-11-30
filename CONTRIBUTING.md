# Contributing to Stovie

Setup, run and check commands are in [docs/development.md](docs/development.md).

## Before you build

- [docs/SPEC.md](docs/SPEC.md) defines scope and behaviour. Check which release a feature belongs to.
- [docs/architecture.md](docs/architecture.md) lists the module and layer rules.
- A change to an architecture decision needs a new record in [docs/adr/](docs/adr/README.md).

## Workflow

- Branch from `main` and open a pull request. Keep it to one topic.
- Use [Conventional Commits](https://www.conventionalcommits.org/), for example `feat(recipes): add portion scaling`.
- Add tests for new behaviour, following the test layers in the architecture doc.
- Update docs and [CHANGELOG.md](CHANGELOG.md) with user-visible changes.
- Never commit secrets or `.env` files.
