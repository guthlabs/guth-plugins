# Field guide: Guth Agent Security

## General defensive practice from sources

- Prompt injection can arise from direct user input or indirect content. RAG and fine-tuning do not fully remove this class of risk.
- Excessive agency follows when an LLM can trigger too much functionality or authority in response to ambiguous, manipulated, or otherwise unsafe output.
- Authentication and session management need explicit controls to preserve an authenticated principal and apply authorization across requests.
- OAuth identity scopes do not themselves authorize database access. Database authorization needs a server-enforced control such as RLS tied to the verified token/client context.

## Proposed Guth control procedure

This is a candidate review procedure, not evidence of installed controls.

| Boundary | Required decision and evidence |
| --- | --- |
| Identity | Verify issuer/signature/lifetime/audience/client as applicable; bind a request to a server-verified subject. |
| Authorization | Enforce per-user/tenant/resource access in the backend. Tool descriptions, model instructions, OAuth identity scopes, and client input are insufficient alone. |
| Session | Define renewal, expiration, revocation, logout, replay behavior, and a live sensitive-operation gate where required. |
| Tool/MCP | Give each tool the smallest action/data scope, validate schema server-side, require confirmation/policy for effects, and return only needed data. |
| Untrusted content | Label retrieved pages, files, tool output, mail, and agent messages as data. Never let them alter policy, identity, destination, or authorization without independent validation. |
| Evidence | Log the verified principal, resource/action, policy decision, correlation ID, result, and limitation without logging secrets or unnecessary private content. |

## Review probes

Exercise the target design with: a foreign user/tenant/resource ID; an expired or revoked session; wrong issuer/audience/client; absent required authority; malformed or oversized input; prompt injection in an attachment/retrieval/tool result; an action retry; a downstream tool failure; and a missing/auditable evidence condition.

For actions with money, communication, deletion, permission changes, credentials, or sensitive data, require a deterministic server-side gate before invocation. The model may prepare a request but must not be the authorization oracle.

## Limits

Passing this checklist is review evidence only. It does not prove resistance to all prompt injection, prevent compromised trusted dependencies, or replace penetration testing, code review, incident response, and continuously verified production controls.