# Guth web engineering field guide

## Evidence levels

**Published standard** means a normative specification such as WCAG 2.2; it does not by itself prove that a route conforms or establish a law in every jurisdiction. **Verification guidance** means an OWASP control set used to assess a design. **Engineering recommendation** means an evidence-backed practice or target, such as Core Web Vitals thresholds. Keep these labels in plans and reviews.

The Guth visual direction is the September 11 design-system brief at `$GUTH_ROOT/Projects/Guth Platform/2026-09-11-design-unification/DESIGN_SYSTEM.md`: cream/forest semantic tokens, clear working navigation, responsive drawer behavior, visible controls, and the requirement to test assembled routes. It is a design direction, not evidence that any Guth site already meets it. Root owns Guth's site map and any full site/security audit.

## Accessible semantic baseline

Use native HTML landmarks, headings in a coherent hierarchy, labelled form controls, real buttons for actions, real links for navigation, and status/error text that works without color alone. Treat custom ARIA widgets as a last resort; when one is required, implement its documented keyboard, focus, name, state, and relationship behavior.

**Published standard:** WCAG 2.2 requires keyboard-operable functionality, no keyboard trap, and its other applicable success criteria. Test the task, not merely the component: keyboard-only navigation, focus entry/return around dialogs/drawers, screen-reader names/status, 320 CSS-pixel reflow, zoom/text enlargement, error recovery, reduced motion, long/localized content, and disabled/loading states.

The current cream/forest palette must be used through semantic roles such as canvas, surface, text, link, border, focus, success, and error. Check real composited states in both themes. A decorative boundary or token contrast is not by itself an accessible focus indication.

## Responsive design and authentication UX

Build from content constraints rather than device labels. Preserve one logical navigation model: a labelled, keyboard-operable drawer/menu on narrow viewports and visible primary navigation when space permits. Avoid fixed minimum widths that create horizontal scrolling. Keep controls comfortably operable, but describe target dimensions as product recommendations rather than WCAG rules unless a specific criterion applies.

For sign-in, consent, and recovery flows, show the current service state, retain non-sensitive entered values when safely possible, associate field and summary errors with their controls, support password managers/autofill and paste, and return people to the intended task after successful authentication. The client never decides that a session, organization, agent, or tenant is authorized; the server validates it on every protected request. Do not imply an account, connection, or provider capability before the supported backend reports it.

## Performance as measured user experience

Use server-rendered semantic public content as a baseline, then add JavaScript for interactions that need it. Reserve layout space for late content, optimize actual high-cost assets, defer noncritical work, and measure representative field and lab flows before choosing a budget.

**Engineering recommendation:** web.dev classifies good field p75 Core Web Vitals as LCP at or below 2.5 seconds, INP at or below 200 milliseconds, and CLS at or below 0.1. Report metric, percentile, page group, device class, collection window, and whether the result is field or lab data. Do not present a target as a current Guth measurement.

## Security and privacy

Authorize private data and every consequential action on the server for the current human identity, workspace/tenant, object, and effect. Use context-appropriate output encoding and input validation; do not let a hidden UI control, a client route, a guessed ID, or model output become authorization.

Use an enforced Content-Security-Policy response header with the smallest practical origins, nonce/hash handling where needed, `frame-ancestors`, and `form-action` appropriate to the route. Start in report-only mode only when a monitored rollout is planned; it is non-blocking. Do not weaken policy broadly to make a widget work. Treat secrets, refresh tokens, service credentials, tenant data, and diagnostic headers as server-only.

**Verification guidance:** OWASP ASVS is a security verification baseline covering authentication, sessions, access control, validation, data protection, and configuration. Map relevant controls to the route and exercise negative cases; a passed lint rule or an HTTP 200 does not establish authorization coverage.

## Progressive enhancement, testing, and CI

Deliver meaningful reading/navigation/form behavior before optional enhancements. When JavaScript, a chat bridge, an external API, or a feature is unavailable, expose an honest loading, unavailable, or recovery state instead of a dead control. Keep design tokens, component contracts, and public navigation data versioned and tested.

Run focused checks appropriate to the change: semantic/keyboard tests, responsive visual checks, unit and integration tests for errors and authorization boundaries, CSP/header tests, performance measurement, and at least one representative end-to-end user task. CI should block regressions with deterministic checks, while human/assistive-technology testing and field telemetry supply the evidence automated checks cannot.

See [the operations reference](OPERATIONS_SPECIALIST.md) for a review-ready sequence and [the source ledger](SOURCES.md) for claim limits.
