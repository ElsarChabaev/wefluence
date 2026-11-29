# ADR-0001: Two-stage matching (dense retrieval → contextual reranking)

* Status: accepted
* Date: 2026-11-29

## Context
We must rank tens of thousands of creators per campaign in real time, while
fit depends on several facets (values, style, community, content) and on the
campaign goal.

## Decision
Stage 1 retrieves the top-N candidates by cosine similarity of fused identity
vectors from a vector index. Hard requirements are applied to that set.
Stage 2 reranks with component-wise similarities and a dampened performance
term, weighted by campaign goal.

## Consequences
+ Scales with approximate nearest-neighbour indexes (HNSW).
+ Reranking is cheap, explainable and tunable per domain.
− Candidates outside the top-N can't be recovered by the reranker; `retrieve_k`
  must be tuned (default 200).
