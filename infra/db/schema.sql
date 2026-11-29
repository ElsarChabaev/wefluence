-- wefluence – PostgreSQL 16 + pgvector schema (target persistence for the prototype)
CREATE EXTENSION IF NOT EXISTS vector;
CREATE EXTENSION IF NOT EXISTS pgcrypto;
CREATE EXTENSION IF NOT EXISTS citext;

CREATE TYPE account_role      AS ENUM ('creator', 'company', 'admin');
CREATE TYPE offer_status      AS ENUM ('draft', 'published', 'closed');
CREATE TYPE application_status AS ENUM ('new', 'accepted', 'rejected', 'withdrawn');
CREATE TYPE collab_status     AS ENUM ('confirmed', 'content_submitted', 'changes_requested',
                                       'content_approved', 'fulfilled', 'paid_out', 'cancelled');

CREATE TABLE account (
  id            uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  role          account_role NOT NULL,
  email         citext UNIQUE,                       -- managed by the identity provider
  display_name  text NOT NULL,
  country       char(2),
  languages     text[] NOT NULL DEFAULT '{}',
  created_at    timestamptz NOT NULL DEFAULT now(),
  deleted_at    timestamptz                          -- GDPR erasure marker
);

CREATE TABLE channel (
  id               uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  account_id       uuid NOT NULL REFERENCES account(id) ON DELETE CASCADE,
  platform         text NOT NULL,                   -- instagram | tiktok | youtube | …
  handle           text NOT NULL,
  followers        integer NOT NULL DEFAULT 0 CHECK (followers >= 0),
  engagement_rate  real NOT NULL DEFAULT 0 CHECK (engagement_rate BETWEEN 0 AND 1),
  synced_at        timestamptz,
  UNIQUE (platform, handle)
);

-- Raw evidence per signal family (questionnaire, open answers, transcripts, …)
CREATE TABLE profile_evidence (
  id          bigserial PRIMARY KEY,
  owner_kind  text NOT NULL,                        -- creator | brand | campaign | product
  owner_id    uuid NOT NULL,
  signal      text NOT NULL CHECK (signal IN ('content','community','values','style','kpi')),
  source      text NOT NULL,                        -- questionnaire | open_answer | channel:youtube | …
  body        text NOT NULL,
  created_at  timestamptz NOT NULL DEFAULT now()
);

-- One identity vector per actor and embedding model version
CREATE TABLE profile_vector (
  owner_kind     text NOT NULL,
  owner_id       uuid NOT NULL,
  model_version  text NOT NULL,
  identity       vector(768) NOT NULL,
  parts          jsonb NOT NULL DEFAULT '{}',       -- per-signal vectors (or refs)
  performance    real NOT NULL DEFAULT 0,
  updated_at     timestamptz NOT NULL DEFAULT now(),
  PRIMARY KEY (owner_kind, owner_id, model_version)
);
CREATE INDEX profile_vector_hnsw ON profile_vector USING hnsw (identity vector_cosine_ops);

CREATE TABLE entity (
  id          uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  company_id  uuid NOT NULL REFERENCES account(id),
  name        text NOT NULL,
  description text NOT NULL DEFAULT '',
  category    text NOT NULL CHECK (category IN ('product','service','brand')),
  media       jsonb NOT NULL DEFAULT '[]'
);

CREATE TABLE offer (
  id            uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  company_id    uuid NOT NULL REFERENCES account(id),
  entity_id     uuid NOT NULL REFERENCES entity(id),
  title         text NOT NULL,
  briefing      text NOT NULL DEFAULT '',
  goal          text NOT NULL DEFAULT 'brand_values',
  fee_cents     bigint NOT NULL CHECK (fee_cents > 0),
  requirements  jsonb NOT NULL DEFAULT '{}',
  min_fit       real NOT NULL DEFAULT 0.55,
  starts_on     date,
  ends_on       date,
  status        offer_status NOT NULL DEFAULT 'draft',
  published_at  timestamptz
);

CREATE TABLE offer_match (
  offer_id     uuid REFERENCES offer(id) ON DELETE CASCADE,
  creator_id   uuid REFERENCES account(id) ON DELETE CASCADE,
  fit_score    smallint NOT NULL CHECK (fit_score BETWEEN 0 AND 100),
  explanation  text NOT NULL,
  declined_at  timestamptz,
  PRIMARY KEY (offer_id, creator_id)
);

CREATE TABLE application (
  id          uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  offer_id    uuid NOT NULL REFERENCES offer(id),
  creator_id  uuid NOT NULL REFERENCES account(id),
  message     text NOT NULL DEFAULT '',
  status      application_status NOT NULL DEFAULT 'new',
  created_at  timestamptz NOT NULL DEFAULT now(),
  UNIQUE (offer_id, creator_id)
);

CREATE TABLE collaboration (
  id                  uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  application_id      uuid NOT NULL UNIQUE REFERENCES application(id),
  status              collab_status NOT NULL DEFAULT 'confirmed',
  fee_cents           bigint NOT NULL,
  escrow_cents        bigint NOT NULL DEFAULT 0,
  creator_paid_cents  bigint NOT NULL DEFAULT 0,
  platform_paid_cents bigint NOT NULL DEFAULT 0,
  refunded_cents      bigint NOT NULL DEFAULT 0
);

CREATE TABLE collab_event (           -- append-only audit trail
  id               bigserial PRIMARY KEY,
  collaboration_id uuid NOT NULL REFERENCES collaboration(id),
  actor_id         uuid,
  action           text NOT NULL,
  from_status      collab_status,
  to_status        collab_status NOT NULL,
  note             text NOT NULL DEFAULT '',
  at               timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE content_submission (
  id               uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  collaboration_id uuid NOT NULL REFERENCES collaboration(id),
  url              text NOT NULL,
  description      text NOT NULL DEFAULT '',
  submitted_at     timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE payment (
  id                uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  collaboration_id  uuid NOT NULL REFERENCES collaboration(id),
  kind              text NOT NULL CHECK (kind IN ('hold','release','refund')),
  party_id          text NOT NULL,
  amount_cents      bigint NOT NULL CHECK (amount_cents >= 0),
  provider_ref      text,
  created_at        timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE notification (
  id           bigserial PRIMARY KEY,
  recipient_id uuid NOT NULL REFERENCES account(id),
  kind         text NOT NULL,
  body         text NOT NULL,
  read_at      timestamptz,
  created_at   timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE admin_audit_log (        -- UC 5.10/5.12/5.13
  id         bigserial PRIMARY KEY,
  admin_id   uuid NOT NULL REFERENCES account(id),
  target     text NOT NULL,
  change     jsonb NOT NULL,
  at         timestamptz NOT NULL DEFAULT now()
);
