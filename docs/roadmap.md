# Roadmap

## Done – foundation

- [x] Market analysis, competitor analysis (28 market actors), requirements analysis with creators and brands
- [x] Conceptual model, role logic and value-based matching approach
- [x] Corporate identity, positioning and the *wefluence spirit*
- [x] Technical concept and prototype architecture
- [x] **v0.1 (this repo):** open-source matching engine, collaboration lifecycle, prototype API, tests, CI

## Phase plan

| Phase | Focus | Engineering milestones |
|---|---|---|
| **1 · Pre-MVP foundation** | consolidate tech base, operationalise system logic | pgvector persistence · migrations · OIDC auth · multilingual sentence-transformer embedder · ingestion skeleton (YouTube first) |
| **2 · MVP alpha** | full end-to-end workflows for creators and brands | Next.js dashboards · Stripe Connect escrow · messaging (UC 5.15–5.18) · offer runtime & briefing uploads · admin views (UC 5.4–5.13) |
| **3 · Closed beta pilot** | validate with selected creators and brands | match-quality evaluation (nDCG, fairness of exposure) · feedback loop into reranking weights · monitoring dashboards (UC 5.22) · error management (UC 5.38) |
| **4 · Public beta** | controlled opening | multimodal embeddings (image/video, transcripts) · community sentiment analysis · Free/Pro tiers |
| **5 · Growth readiness** | scale | HNSW tuning, sharding · process automation · contract templates · predictive analytics · Matching-as-a-Service API for other domains |

## Open-source roadmap

- [ ] Publish `wefluence-engine` on PyPI
- [ ] Benchmark dataset (synthetic creators/campaigns with relevance labels)
- [ ] Fairness report: exposure by follower tier
- [ ] Additional domain adapters (mentoring, startup ↔ investor)
- [ ] Docs site

Ideas and priorities are discussed in GitHub Issues and Discussions.
