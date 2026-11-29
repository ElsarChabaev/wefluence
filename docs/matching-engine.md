# The wefluence Matching Engine

> *Fit between two actors is not a binary property, not a static attribute and
> not a one-dimensional metric. It is a high-dimensional relational phenomenon
> that emerges from semantic, stylistic, cultural, performative and contextual
> properties.*

This document describes the concepts behind `packages/engine` and how they map
to code.

## 1. Five architectural decisions

| # | Decision | Code |
|---|---|---|
| 1 | Structure identity **geometrically** instead of describing it with attributes. | `vectors.py`, `profile.py` |
| 2 | Operationalise fit as **semantic proximity** in a shared space instead of category overlap. | `vectors.cosine`, `retrieval.py` |
| 3 | Build identity profiles **multimodally** (text, image, video, audio, community) instead of relying on self-reported data only. | `embeddings.Embedder`, `SignalKind` |
| 4 | **Separate identity-constitutive signals from performative metrics** to reduce popularity bias. | `vectors.fuse` (KPI excluded), `profile.performance_score` |
| 5 | Match in **two stages**: dense retrieval for scale, contextual reranking for precision. | `engine.MatchingEngine.match`, `rerank.py` |

The innovation is not a single algorithm – it is the combination of these
decisions. The core (shared identity space, geometric fit, multimodal
profiling, two-stage matching) is **invariant across domains**; only the input
signals, training data and reranking weights are calibrated per domain.

## 2. From registration to profile vector

Registration follows the same four layers for creators and companies:

1. **Base data** – personal / company facts, fields of activity, topics, goals.
2. **Linked sources** – social profiles, website, shop, press, portfolio. These
   are *data anchors* for passive analysis.
3. **Multiple-choice questionnaire** – consistent, weightable signals on values,
   style and strategic priorities.
4. **Open questions** (text or voice) – attitude, motivation, ethics,
   communication principles, self-image.

In parallel, linked channels are analysed: videos are transcribed, recurring
narratives and topic clusters are extracted, visuals are embedded, and the
**community layer** (comments, reactions, sentiment, recurring themes) is read
as a signal of the relationship between creator and audience.

All evidence is grouped into signal families:

| `SignalKind` | Meaning | Part of identity? |
|---|---|---|
| `CONTENT` | topics, narratives, captions, transcripts, visual semantics | ✅ |
| `COMMUNITY` | audience themes, tonality, sentiment, bonding | ✅ |
| `VALUES` | questionnaire answers, ethics, mission | ✅ |
| `STYLE` | tone of voice, aesthetics, communication style | ✅ |
| `KPI` | reach, engagement | ❌ performative only |

Each family is embedded (mean of normalised evidence vectors), normalised and
fused with weights (default `content 0.35 · values 0.30 · style 0.20 ·
community 0.15`) into a single L2-normalised **profile vector** – the
"semantic character vector" of the actor.

## 3. Stage 1 – dense retrieval

Profile vectors of one actor kind live in a `VectorIndex`. The reference
`InMemoryVectorIndex` does exact cosine search with NumPy; production uses the
same protocol on top of **pgvector (HNSW)** – see `infra/db/schema.sql`.
Retrieval returns the top-N (`retrieve_k`, default 200) semantically closest
candidates.

## 4. Hard requirements

Cooperation offers may define *must* criteria (requirements doc, UC 5.27/5.33):
platform, follower range, minimum engagement rate, topic area, language,
country. They are evaluated **after** retrieval so that semantic fit stays the
primary signal. `Requirements.check()` returns human-readable reasons for every
failed rule (transparency).

## 5. Stage 2 – contextual reranking

For each eligible candidate the reranker computes

```
total = Σ w_i · s_i / Σ w_i        (only over components where both sides have evidence)

s_identity  = unit(cos(identity_q, identity_c))
s_values    = unit(cos(values_q,   values_c))      … style, community, content
s_perf      = 0.7 · min(ER, 15%)/15% + 0.3 · min(log10(1+followers)/log10(1+100k), 1)
unit(x)     = (x + 1) / 2
```

Weights are **contextual** – they depend on the campaign goal:

| Goal | identity | values | style | community | content | performance |
|---|---|---|---|---|---|---|
| `awareness` | .35 | .15 | .10 | .10 | .10 | .20 |
| `conversion` | .35 | .15 | .10 | .10 | .15 | .15 |
| `community` | .30 | .15 | .10 | .30 | .05 | .10 |
| `brand_values` | .30 | .35 | .15 | .10 | .05 | .05 |

The result is a 0–100 **fit score** plus an explanation string
(`fit 78/100 · identity 0.77 · values 0.84 · … · topics: vegan, food`).

### Why popularity cannot dominate

* Followers never enter the identity vector.
* In the performance term, engagement quality weighs 70 %, reach only 30 % and
  reach is logarithmic **and saturates** at 100 k followers.
* The performance weight itself is at most 20 %.

A 2.4 M-follower account with off-brand values therefore ranks below a
18 k-follower creator whose values, style and content align (see
`tests/test_engine.py::test_value_aligned_micro_creator_beats_off_topic_mega_creator`).

## 6. Symmetry

The same machinery ranks **creators for a campaign** (brand dashboard) and
**campaigns for a creator** (creator dashboard, UC 5.34): campaigns are just
another pool in the engine.

## 7. Embedders

| Embedder | Use | Notes |
|---|---|---|
| `HashingEmbedder` | tests, demos, offline | deterministic signed feature hashing (uni+bigrams, light DE/EN stemming); not deeply semantic |
| `SentenceTransformerEmbedder` | production text | install `wefluence-engine[ml]`; multilingual default `paraphrase-multilingual-mpnet-base-v2` |
| *planned* CLIP-style image/video encoder | visual identity | frames + thumbnails into the same space |
| *planned* Whisper transcription | audio/video | transcripts feed `CONTENT`/`STYLE` |

Anything implementing `Embedder.embed(texts) -> (n, dim)` can be plugged in.

## 8. Transsectoral potential

Because the engine only knows *actors*, *signals* and *weights*, the same core
applies wherever "who fits whom" matters:

* **Recruiting** – candidates ↔ roles/cultures (implemented as an example domain)
* **Healthcare / psychotherapy** – therapeutic alliance between therapist and patient
* **Startups ↔ investors** – shared values, compatible risk appetite
* **Education** – learners ↔ mentors, teachers, content
* **Culture** – artists ↔ galleries, labels, publishers, residencies
* **Science** – complementary researchers for interdisciplinary projects
* **Non-profit** – funders ↔ projects

Each domain requires only calibration of input signals, training data and
reranking weights. Sensitive domains (health, politics) need additional
safeguards – see [privacy-and-ethics.md](privacy-and-ethics.md).

## 9. Evaluation (planned)

* Offline: nDCG@k / recall@k against labelled historical cooperations.
* Fairness: exposure distribution across follower tiers (Gini of impressions).
* Online: application rate, acceptance rate, content approval on first
  submission, repeat cooperations, community sentiment after posts.
* Learning loop: outcomes of finished cooperations tune reranking weights.
