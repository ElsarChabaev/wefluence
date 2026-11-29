# Privacy, security & ethics

wefluence models *people*. That brings responsibility.

## GDPR principles applied

| Principle | Implementation |
|---|---|
| Lawfulness & consent | Channel analysis only for accounts the user linked themselves; questionnaire answers are explicit. |
| Purpose limitation | Profile vectors are used for matching and the user's own insights – never sold. |
| Data minimisation | Raw comments are reduced to aggregated community signals; vectors, not texts, are stored long-term where possible. |
| Transparency | Every match carries an explanation; the matching logic is open source. |
| Rights of data subjects | Export and deletion of profile + vectors (`MatchingEngine.remove`), re-computation on profile change. |
| Security | TLS, encryption at rest, least-privilege access, audit log for admin changes. |
| Residency | Hosting in the EU. |

## Ethical guardrails

* **Fit over reach.** Popularity is deliberately dampened so that small and
  mid-sized creators get fair exposure.
* **No sensitive-trait inference.** The engine must not infer or use health,
  religion, ethnicity, sexual orientation or political opinion for matching.
* **Minors and vulnerable audiences.** Offers for age-restricted products
  (alcohol, gambling, etc.) are never matched to creators whose audience is
  predominantly minors; ad labelling is mandatory (A-2).
* **Human in the loop.** Creators decide which offers they apply to; companies
  decide whom they accept and approve every piece of content (A-6).
* **Sensitive domains.** Transsectoral uses such as healthcare or politics
  require a dedicated risk assessment (EU AI Act classification) before any
  deployment.

## Reporting

Security issues: see [SECURITY.md](../SECURITY.md).
