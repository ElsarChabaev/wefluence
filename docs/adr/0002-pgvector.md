# ADR-0002: PostgreSQL + pgvector as primary store

* Status: accepted
* Date: 2026-11-29

## Context
We need relational integrity (offers, applications, payments, audit log) and
vector search over profile vectors.

## Decision
Use PostgreSQL 16 with the pgvector extension and HNSW indexes. The engine
talks to it through the `VectorIndex` protocol.

## Consequences
+ One database, transactional consistency between matches and business data.
+ EU-hostable managed offerings exist.
− At very large scale a dedicated vector DB may be needed; the protocol keeps
  that swap local.
