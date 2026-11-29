# Architecture

## Goals (from the specification)

| ID | Goal | Where |
|---|---|---|
| HZ-1 | Registration & user management for creators and companies | `services/api` (`/creators`, `/companies`); OIDC planned |
| HZ-2 | Matching of creators and campaigns | `packages/engine` |
| HZ-3 | Create & manage campaigns (entities → offers → distribution) | `service.Platform.create_offer/publish_offer` |
| HZ-4 | Automated payment handling | `domain/collaboration.FeePolicy`, `domain/payments` |
| HZ-5 | Direct communication | notifications today, messaging subsystem planned |
| HZ-6 | Monitoring & reporting | planned (`monitoring` service, social APIs) |
| HZ-7 | Security & GDPR | [privacy-and-ethics.md](privacy-and-ethics.md) |
| HZ-8 | Scalability & modularity | protocols for embedder, index, payments; subsystem split below |

## System context

```mermaid
flowchart LR
  creator([Creator]) -->|web / mobile| web[apps/web<br/>Creator & Brand dashboards]
  brand([Company / Agency]) --> web
  admin([Admin]) --> web
  web --> api[services/api<br/>FastAPI]
  api --> engine[packages/engine<br/>Matching Engine]
  api --> db[(PostgreSQL<br/>+ pgvector)]
  engine --> db
  api --> pay[[Payment provider<br/>Stripe Connect / PayPal / SEPA]]
  ingest[Ingestion workers] --> social[[Instagram · TikTok · YouTube APIs]]
  ingest --> models[[Embedding models<br/>text · image · audio]]
  ingest --> db
  api --> mail[[E-mail / push]]
```

## Subsystems

The specification structures the customer view into subsystems. Each maps to a
module with a narrow interface so it can later become its own service:

| Subsystem | Responsibility | Status |
|---|---|---|
| **Identity & profile** | registration, 4-layer onboarding, profile data & settings (UC 5.1–5.3, 5.19–5.21) | basic |
| **Ingestion** | pull linked channels, transcribe, embed, community analysis | planned |
| **Matching** | profile vectors, retrieval, filters, reranking, explanations (UC 5.33–5.34) | ✅ |
| **Campaigns** | entities, offers, publishing, applications, collaborations (UC 5.23–5.37) | ✅ |
| **Payments** | escrow hold, payout, refund, success fee (UC 5.31–5.32) | ✅ (fake provider) |
| **Messaging & notifications** | inbox, compose, delete, event notifications (UC 5.15–5.18) | notifications ✅ |
| **Monitoring** | per-user dashboards, campaign KPIs, community sentiment (UC 5.22) | planned |
| **Admin** | system dashboard, settings, user/admin/customer management, audit log (UC 5.4–5.13) | planned |
| **Error management** | classify, auto-correct, log, escalate (UC 5.38) | planned |

## Collaboration lifecycle

```mermaid
stateDiagram-v2
  [*] --> confirmed: company accepts application<br/>(fee held in escrow)
  confirmed --> content_submitted: creator uploads
  changes_requested --> content_submitted: creator re-uploads
  content_submitted --> changes_requested: company requests changes (feedback required)
  content_submitted --> content_approved: company approves
  content_approved --> fulfilled: company confirms fulfilment
  fulfilled --> paid_out: system pays creator & success fee
  confirmed --> cancelled
  content_submitted --> cancelled
  changes_requested --> cancelled
  content_approved --> cancelled
  paid_out --> [*]
  cancelled --> [*]
```

Cancellation policy: before any content was submitted the company gets a full
refund. If the **company** cancels after the creator delivered work, a
configurable kill fee (default 25 %) goes to the creator. All transitions are
role-checked and recorded in an event history (audit trail).

## Domain model

```mermaid
erDiagram
  ACCOUNT ||--o| CREATOR : is
  ACCOUNT ||--o| COMPANY : is
  CREATOR ||--o{ CHANNEL : owns
  CREATOR ||--o{ PROFILE_VECTOR : "has (per model version)"
  COMPANY ||--o{ ENTITY : offers
  ENTITY ||--o{ OFFER : "is promoted by"
  OFFER ||--o{ OFFER_MATCH : "matched to"
  CREATOR ||--o{ OFFER_MATCH : receives
  OFFER ||--o{ APPLICATION : receives
  CREATOR ||--o{ APPLICATION : submits
  APPLICATION ||--o| COLLABORATION : "becomes"
  COLLABORATION ||--o{ CONTENT_SUBMISSION : contains
  COLLABORATION ||--o{ COLLAB_EVENT : logs
  COLLABORATION ||--o{ PAYMENT : moves
  ACCOUNT ||--o{ NOTIFICATION : receives
```

The physical schema is in [`infra/db/schema.sql`](../infra/db/schema.sql).

## Technology choices

| Concern | Choice | Rationale |
|---|---|---|
| Engine | Python + NumPy | ML ecosystem, simple protocols, easy to embed |
| API | FastAPI + Pydantic v2 | typed contracts, OpenAPI out of the box |
| Storage | PostgreSQL 16 + pgvector (HNSW) | one database for relational data *and* vectors ([ADR-0002](adr/0002-pgvector.md)) |
| Embeddings | pluggable `Embedder` | swap baseline ↔ multilingual / multimodal models ([ADR-0003](adr/0003-pluggable-embeddings.md)) |
| Payments | provider port (Stripe Connect first) | no custody of funds (AB-4) |
| Web | Next.js + design tokens | role-specific dashboards on a shared design system |
| Auth | OIDC (e.g. Keycloak / Auth0), JWT | prototype uses `X-Actor-Id` header only |
| Deployment | Docker, EU region hosting | GDPR, data residency |

## Security

* Authorisation is enforced in the service layer (only parties of a
  collaboration see it – A-7; only companies review; only the system pays out).
* Passwords never stored in plain text (Argon2id via the identity provider),
  account lockout after repeated failures, session timeout (UC 5.2/5.3).
* Encryption in transit (TLS) and at rest; secrets via environment/secret store.
* Every admin change to customer data is audit-logged with timestamp and actor
  (UC 5.13).
