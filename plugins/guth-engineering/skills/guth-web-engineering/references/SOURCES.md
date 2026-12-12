# Web engineering source ledger

Accessed 2026-09-11. These sources distinguish specifications from security and implementation guidance; none is a completed Guth site audit.

| Claim | Source | Source date / access date | Classification and limit |
| --- | --- | --- | --- |
| Keyboard operation and escape from keyboard focus are WCAG 2.2 success criteria; conformance applies to the whole applicable content/task. | [W3C WCAG 2.2](https://www.w3.org/TR/WCAG22/) | W3C Recommendation, 2023-10-05; accessed 2026-09-11 | Published accessibility standard. It requires route-level evidence, not palette inspection alone. |
| WCAG 2.2 adds criteria including focus-not-obscured, target size, consistent help, and accessible authentication. | [What's new in WCAG 2.2](https://www.w3.org/WAI/standards-guidelines/wcag/new-in-22/) | W3C page; accessed 2026-09-11 | Published-standard explainer, not a substitute for the normative criterion text. |
| LCP, INP, and CLS good thresholds are assessed at the 75th percentile of page views. | [web.dev Core Web Vitals thresholds](https://web.dev/articles/defining-core-web-vitals-thresholds) | Updated 2025-05-07; accessed 2026-09-11 | Engineering recommendation and measurement convention, not a guarantee of task usability. |
| CSP response headers are the preferred full-feature delivery mechanism; report-only policies do not enforce. | [OWASP Content Security Policy Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Content_Security_Policy_Cheat_Sheet.html) | OWASP guidance; accessed 2026-09-11 | Security guidance grounded in the CSP standard; policy still needs route-specific validation. |
| OWASP ASVS provides verification requirements across authentication, sessions, access control, validation, data protection, and configuration. | [OWASP ASVS developer guide](https://devguide.owasp.org/en/11-security-gap-analysis/01-guides/02-asvs/) | OWASP guidance; accessed 2026-09-11 | Verification guidance, not legal certification or proof that a control is implemented. |

The Guth design-system path cited in [the field guide](FIELD_GUIDE.md) is local product evidence, not a published external standard.
