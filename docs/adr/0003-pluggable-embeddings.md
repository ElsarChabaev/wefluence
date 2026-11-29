# ADR-0003: Pluggable embedders, deterministic baseline

* Status: accepted
* Date: 2026-11-29

## Context
Embedding models evolve quickly and are heavy dependencies. Tests and CI must
be fast and deterministic.

## Decision
Define an `Embedder` protocol. Ship `HashingEmbedder` (no ML dependency,
deterministic) for tests and demos and a `SentenceTransformerEmbedder` adapter
behind the optional `[ml]` extra. Profile vectors store the model version so
that a model change triggers re-embedding.

## Consequences
+ CI runs in seconds; contributors don't need GPUs.
− Demo-quality semantics with the baseline (no synonym understanding).
