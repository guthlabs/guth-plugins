# Web engineering operations specialist reference

Use this reference for an independently ownable route, component, audit finding, or test slice. Preserve the owning repository and let the lead review the artifact and evidence before reporting completion.

## Plan

State the route, audience, user task, data class, authentication/authorization boundary, responsive constraints, semantic structure, performance hypothesis, and threat model. Mark which requirements are WCAG criteria, OWASP verification controls, or Guth recommendations.

## Implement

1. Start with semantic content, controls, labels, and keyboard behavior.
2. Apply Guth semantic tokens in both themes and responsive layout constraints.
3. Keep auth/session/tenant decisions on the server; make UI recovery state truthful.
4. Add CSP and other headers/configuration through the owning deployment path.
5. Add enhancement only when the baseline and unavailable/error states remain usable.

## Verify and report

Exercise keyboard/focus, screen-reader names, narrow viewport/reflow, zoom, both themes, long/error/loading states, valid and denied auth paths, CSP/header behavior, and a representative user journey. Measure performance where a change can affect it. Record command/test scope, route/environment, results, and remaining limits. Do not turn a component-level check into a whole-site accessibility or security conclusion.
