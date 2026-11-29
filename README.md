<div align="center">

# wefluence

**Infrastructure for a self-determined creator economy.**

Open-source infrastructure for a self-determined, value-based creator economy –
built around a universal **semantic matching engine** that models identity
geometrically and measures *fit*, not just reach.

[![CI](https://github.com/ElsarChabaev/wefluence/actions/workflows/ci.yml/badge.svg)](https://github.com/ElsarChabaev/wefluence/actions/workflows/ci.yml)
[![License: Apache 2.0](https://img.shields.io/badge/License-Apache_2.0-865DFF.svg)](LICENSE)
![Python 3.11+](https://img.shields.io/badge/python-3.11%2B-111111.svg)
![Status: alpha](https://img.shields.io/badge/status-alpha-D4D6D9.svg)

[Vision](docs/vision.md) · [Architecture](docs/architecture.md) · [Matching Engine](docs/matching-engine.md) · [Requirements](docs/requirements.md) · [Roadmap](docs/roadmap.md) · [Deutsch](docs/de/README.md)

</div>

---

## Why wefluence?

Global influencer marketing grew from ≈ 1.7 bn USD (2016) to more than
32 bn USD (2025), yet the market still runs without shared
infrastructure, standards or trust:

| | Today | With wefluence |
|---|---|---|
| **Creators** | No reliable access to fitting brands, little control over deals, agencies take large cuts, pressure to promote products that contradict their values. | A free workspace that continuously surfaces offers that *fit who they are*. Full control over every cooperation. |
| **Brands** | Manual search, decisions based on isolated metrics, wasted budget, reputational risk from misaligned partners. | Campaign builder + semantic matching + transparent end-to-end process with escrowed payments and monitoring. |
| **Market** | Fragmented island solutions, short-term transactional logic, eroding trust in recommendations. | A recommendation culture built on genuine alignment between product, creator and community. |

## What makes the engine different

Most matching systems compare **keyword lists and follower counts**. The
wefluence engine treats fit as a *high-dimensional relational phenomenon*:

1. **Identity is geometric, not attributive.** Every actor – creator, brand,
   campaign, product – is a vector in a shared, multimodal identity space.
2. **Fit is semantic proximity** (cosine similarity), not category overlap.
3. **Profiles are multimodal:** content, community, values and style signals
   from text, image, video transcripts and questionnaires.
4. **Identity ≠ popularity.** Reach and engagement are *performative* signals,
   kept out of the identity vector and only enter a dampened, saturating
   performance term → systematically less popularity bias.
5. **Two stages:** dense retrieval for scale, then a contextual, goal-aware
   reranker for precision – with a human-readable explanation for every match.

The core is **domain-agnostic**. Influencer marketing is the first use case;
the same engine ranks candidates for roles (see
[`domains/recruiting.py`](packages/engine/src/wefluence_engine/domains/recruiting.py))
without touching a single line of core code.

```text
          ┌──────────── Registration (4 layers) ────────────┐
creator → │ base data · linked channels · questionnaire ·  │ → content / community /
brand   → │ open answers (text/voice) + passive analysis    │   values / style / KPI
          └─────────────────────────────────────────────────┘          │
                                                                       ▼
                          fuse identity parts (KPI excluded) → profile vector
                                                                       │
 campaign ─► Stage 1  dense retrieval (cosine, top-N) ─► hard requirements
          ─► Stage 2  contextual reranking (goal presets) ─► ranked, explained matches
```

## Quickstart

```bash
git clone https://github.com/ElsarChabaev/wefluence.git
cd wefluence
make install      # engine + API in editable mode (Python ≥ 3.11)
make test         # 26 tests: engine, lifecycle, end-to-end API
make demo         # rank the demo creators for a demo campaign
make api          # http://localhost:8000/docs  (OpenAPI UI)
```

```python
from wefluence_engine import MatchingEngine, CampaignGoal
from wefluence_engine.samples import demo_creators, demo_campaign_oat_drink

engine = MatchingEngine()
for creator in demo_creators():
    engine.upsert(creator)

for m in engine.match(demo_campaign_oat_drink(), "creator", goal=CampaignGoal.BRAND_VALUES):
    print(m.fit_score, m.name)
```

```
77 Lena Grünwald     # 18k followers, vegan zero-waste cooking – values, style and topics align
57 Mara Wohnt
57 Aylin Runs
57 Jonas codes
49 Max Hardstyle     # 3.3M followers, luxury & crypto – popular, but no fit
```

`m.explain()` returns the full breakdown, e.g.
`fit 77/100 · identity 0.77 · values 0.84 · style 0.88 · … · topics: food, sustainability, vegan`.
Hard criteria (platform, follower range, engagement, topics, language, country)
are passed as `Requirements(...)`.

## Repository layout

```
wefluence/
├── packages/engine/        # wefluence-engine – universal semantic matching (Python, NumPy)
│   ├── src/wefluence_engine/
│   │   ├── vectors.py      #   identity space, fusion, cosine
│   │   ├── embeddings.py   #   Embedder protocol, hashing baseline, sentence-transformers adapter
│   │   ├── profile.py      #   actor profiles, performance score (popularity-dampened)
│   │   ├── retrieval.py    #   stage 1: vector index (in-memory; pgvector/FAISS via protocol)
│   │   ├── filters.py      #   hard requirements with human-readable reasons
│   │   ├── rerank.py       #   stage 2: contextual, goal-aware reranker
│   │   ├── engine.py       #   two-stage facade, symmetric creator/brand views
│   │   └── domains/        #   influencer (first domain) · recruiting (transsectoral proof)
│   └── tests/
├── services/api/           # wefluence-api – FastAPI prototype of the platform workflows
│   ├── src/wefluence_api/
│   │   ├── domain/         #   collaboration state machine, escrow & fee policy, payments port
│   │   ├── service.py      #   offers, matching, applications, review, payout, notifications
│   │   └── main.py         #   HTTP routes (OpenAPI)
│   └── tests/
├── apps/web/               # creator & brand dashboards (static brand prototype → Next.js)
├── design/                 # design tokens from the Corporate Identity (colors, type)
├── infra/                  # PostgreSQL + pgvector schema, Docker
├── examples/               # runnable demos
└── docs/                   # vision, architecture, engine, requirements, ADRs, roadmap
```

## Platform workflow (prototype API)

| Step | Who | Endpoint | Spec |
|---|---|---|---|
| Register | creator / company | `POST /creators`, `POST /companies` | UC 5.1 |
| Add product / service | company | `POST /entities` | UC 5.26 |
| Create offer | company | `POST /offers` | UC 5.27 |
| Preview matches | company | `GET /offers/{id}/preview` | UC 5.33 |
| Publish → matching → notify | company | `POST /offers/{id}/publish` | UC 5.28 / 5.33 |
| See only fitting offers | creator | `GET /me/offers` | UC 5.34 |
| Apply / decline | creator | `POST /offers/{id}/apply` · `/decline` | UC 5.36 |
| Accept → escrow hold | company | `POST /applications/{id}/accept` | UC 5.29 |
| Upload content | creator | `POST /collaborations/{id}/content` | UC 5.37 |
| Approve / request changes | company | `POST /collaborations/{id}/review` | UC 5.30 |
| Confirm → automatic payout | company | `POST /collaborations/{id}/fulfil` | UC 5.31 / 5.32 |
| Cancel (refund / kill fee) | either party | `POST /collaborations/{id}/cancel` | UC 5.25 |

## Principles

* **Self-determination** – creators decide which cooperations they accept.
* **Integrity & authenticity** – fit over reach; recommendations people can trust.
* **Transparency** – every match is explainable; the matching logic is open source.
* **Free access, fair success** – no entry barriers; a success fee only when a
  cooperation is actually realised.
* **Responsibility** – GDPR-first, data minimisation, protection of minors and
  vulnerable audiences. See [docs/privacy-and-ethics.md](docs/privacy-and-ethics.md).

## Status & roadmap

`v0.1` – alpha. The engine, the collaboration lifecycle and the HTTP API are
implemented and tested; storage is in-memory, embeddings use a deterministic
baseline. Next: pgvector persistence, multimodal encoders, OIDC auth, Stripe
Connect escrow, dashboards. Full plan in [docs/roadmap.md](docs/roadmap.md).

## Contributing

Contributions are very welcome – especially on embeddings, evaluation of
match quality, fairness metrics and the dashboards. Start with
[CONTRIBUTING.md](CONTRIBUTING.md) and the
[good first issues](https://github.com/ElsarChabaev/wefluence/issues).

## License

[Apache License 2.0](LICENSE). The *wefluence* name and logo are trademarks of
their owners and are not covered by the code license.
