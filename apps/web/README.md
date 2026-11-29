# apps/web

Static brand prototype (`index.html`) using the design tokens from `/design`.
Open it directly in a browser.

## Planned dashboards (Next.js + TypeScript)

| Route | Audience | Content |
|---|---|---|
| `/creator` | creators | matched offers, cooperation pipeline, earnings, identity & community insights, growth navigator |
| `/brand` | companies | brand identity, entities, campaign builder, match previews, applications, content approval, budget & performance |
| `/admin` | admins | system dashboard, user / customer management, audit log, error management |

The dashboards consume the OpenAPI contract of `services/api` (generated
TypeScript client).
