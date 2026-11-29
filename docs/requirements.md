# Requirements specification (summary)

Condensed English version of the project's *Pflichtenheft* (functional
specification). Each use case lists purpose, actors and implementation status.
IDs follow the original document so issues and PRs can reference them
(e.g. `UC 5.29`).

## Assumptions

| ID | Assumption |
|---|---|
| A-1 | Creators and companies have active social media accounts with relevant reach. |
| A-2 | Creators are responsible for complying with contractual obligations and advertising rules (e.g. ad labelling). |
| A-3 | Companies deposit the cooperation fee in advance (escrow) to enable automated payouts. |
| A-4 | Instagram, TikTok and YouTube APIs provide data for campaign monitoring. |
| A-5 | Phase 1 matching may be rule-based; it is then extended by AI. *(This repo already ships the semantic engine; hard rules run as filters.)* |
| A-6 | Final approval of campaign content always rests with the company. |
| A-7 | Users only ever see data of their own campaigns. |
| A-8 | The platform brokers and manages cooperations; it does not produce content. |

## Boundaries

AB-1 no performance guarantee · AB-2 no manual verification (automated QA) ·
AB-3 no legal advice (standard templates) · AB-4 no custody of funds (external
providers) · AB-5 no content creation tools · AB-6 no full CRM.

## Use-case catalogue

Legend: ✅ implemented in the prototype · 🟡 partial · ⬜ planned

### Access
| UC | Name | Actors | Status |
|---|---|---|---|
| 5.1 | Registration (validated input, unique e-mail, password strength, confirmation e-mail) | user | 🟡 profile creation; credentials via OIDC planned |
| 5.2 | Login (lockout after repeated failures) | user | ⬜ |
| 5.3 | Logout (incl. inactivity timeout) | user | ⬜ |

### Administration
| UC | Name | Status |
|---|---|---|
| 5.4 | Admin view (own data, activity) | ⬜ |
| 5.5 | System dashboard (server status, user stats, error logs) | ⬜ |
| 5.6 | System details (drill-down, filters) | ⬜ |
| 5.7 | Adjust system settings (validation, conflict checks) | ⬜ |
| 5.8 | User management overview | ⬜ |
| 5.9 | Admin management overview | ⬜ |
| 5.10 | Edit admin data (audit-logged) | ⬜ |
| 5.11 | Customer management overview | ⬜ |
| 5.12 | Edit customer data (audit-logged) | ⬜ |
| 5.13 | View / edit a customer's subsystem data (every change logged with time + actor) | ⬜ |

### Customer view & subsystems
| UC | Name | Status |
|---|---|---|
| 5.14 | Customer view – entry to subsystems | ⬜ (web) |
| 5.15 | Messages & notifications subsystem | 🟡 notifications |
| 5.16 | Compose message | ⬜ |
| 5.17 | Read message / notification | 🟡 `GET /me/notifications` |
| 5.18 | Delete message / notification | ⬜ |
| 5.19 | Profile subsystem | 🟡 |
| 5.20 | Change profile data | ⬜ |
| 5.21 | Change profile settings | ⬜ |
| 5.22 | Monitoring subsystem (dashboards, KPIs, detail views) | ⬜ |

### Campaigns – company side
| UC | Name | Status |
|---|---|---|
| 5.23 | Campaign subsystem (end-to-end cooperation handling) | ✅ |
| 5.24 | View ongoing & finished cooperations with status | 🟡 per collaboration |
| 5.25 | Cancel cooperation early (refund / penalty per policy, notify all parties) | ✅ |
| 5.26 | Add entity (product / service / brand) | ✅ |
| 5.27 | Create cooperation offer (entity, description, fee, requirements, runtime, briefing) | ✅ (runtime & attachments ⬜) |
| 5.28 | Publish offer → hand over to matching | ✅ |
| 5.29 | Review applications, accept / reject (accept → escrow hold) | ✅ |
| 5.30 | Review content: approve / reject / request changes with feedback | ✅ |
| 5.31 | Confirm fulfilment | ✅ |
| 5.32 | Automatic payout to creator and success fee to platform | ✅ |
| 5.33 | Run matching (only suitable creators see the offer) | ✅ |

### Campaigns – creator side
| UC | Name | Status |
|---|---|---|
| 5.34 | View available offers (only matched ones, sorted) | ✅ |
| 5.35 | View offer details | 🟡 |
| 5.36 | Apply or decline (declined offers disappear) | ✅ |
| 5.37 | Upload advertising content (format / size validation) | ✅ URL-based |

### Cross-cutting
| UC | Name | Status |
|---|---|---|
| 5.38 | Error management: classify (technical / business / security), severity, auto-correct, log, escalate | ⬜ |

## Test cases

Every use case in the original document comes with test cases (success path,
unauthorised access, invalid input, unavailable dependency). The automated
tests in `packages/engine/tests` and `services/api/tests` cover the implemented
use cases; new use cases must ship with tests of the same categories.
