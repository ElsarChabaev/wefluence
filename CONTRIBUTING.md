# Contributing to wefluence

Thank you for helping build a fairer creator economy!

## Getting started

```bash
git clone https://github.com/ElsarChabaev/wefluence.git && cd wefluence
python -m venv .venv && source .venv/bin/activate
make install
make test lint
```

## Where help is most valuable

* **Embeddings** – multilingual and multimodal `Embedder` implementations.
* **Evaluation** – synthetic benchmark data, nDCG/recall metrics, fairness of exposure.
* **Persistence** – a `VectorIndex` on pgvector, repository layer for the API.
* **Use cases** – pick an open UC from [docs/requirements.md](docs/requirements.md).
* **Dashboards** – creator and brand UIs in `apps/web` using the design tokens.

## Workflow

1. Open or pick an issue; for larger changes discuss the approach first.
2. Branch from `main`, keep PRs focused, write tests.
3. Use [Conventional Commits](https://www.conventionalcommits.org/) (`feat:`, `fix:`, `docs:` …).
4. For architectural decisions add an ADR under `docs/adr/`.

## Rules

* Never commit real personal data. Fixtures use invented creators and brands.
* The engine core must stay domain-agnostic – domain logic goes into `domains/`.
* Money is integer cents. State changes go through the collaboration state machine.

By contributing you agree that your contributions are licensed under the
Apache License 2.0 and you follow our [Code of Conduct](CODE_OF_CONDUCT.md).
