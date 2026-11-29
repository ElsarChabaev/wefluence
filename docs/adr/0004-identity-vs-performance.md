# ADR-0004: Keep performative metrics out of the identity vector

* Status: accepted
* Date: 2026-11-29

## Context
KPI-driven matching reproduces popularity: large accounts win regardless of
fit, small creators get no exposure, brands get mismatched partners.

## Decision
`SignalKind.KPI` is never fused into the identity vector. Performance enters
only the reranker via `performance_score` (70 % engagement quality, 30 %
log-scaled reach saturating at 100 k followers) with a weight ≤ 20 %.

## Consequences
+ Systematically lower popularity bias; fairer exposure across tiers.
+ Brands that need reach can still pick the `awareness` goal.
− Reach-maximising campaigns may need a dedicated mode later.
