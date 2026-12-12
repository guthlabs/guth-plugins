# Generative UI source ledger

Accessed 2026-09-11. These are primary project or vendor documentation sources. “Operational inference” is Guth guidance derived from the cited source and is not a published standard.

| Claim | Source | Source date / access date | Limit |
| --- | --- | --- | --- |
| MCP Apps connects a tool-declared `ui://` resource to a sandboxed host iframe and host-mediated bridge calls. | [MCP Apps overview](https://modelcontextprotocol.io/extensions/apps/overview) | Official extension documentation; accessed 2026-09-11 | Extension support varies by host; it is not browser or native-app authority. |
| MCP App resources use deny-by-default CSP and the App helper is a bridge convenience, not a substitute for server authorization. | [Build an MCP App](https://modelcontextprotocol.io/extensions/apps/build) | Official documentation; accessed 2026-09-11 | The tutorial is a build pattern, not a compatibility guarantee. |
| json-render separates a catalog of allowed outputs from a platform-specific component/action registry. | [json-render registry](https://json-render.dev/docs/registry) | Official project documentation; accessed 2026-09-11 | It does not make all generated props/actions safe without the application's own validation. |
| A2UI defines declarative UI messages and client-side rendering from a component catalog rather than arbitrary executable code. | [A2UI introduction](https://a2ui.org/introduction/what-is-a2ui/) | Official project documentation; accessed 2026-09-11 | It is a protocol, not a styling system or proof of deployment compatibility. |
| Vercel AI SDK UI renders UI from application-provided tool results and components. | [AI SDK generative user interfaces](https://ai-sdk.dev/docs/ai-sdk-ui/generative-user-interfaces) | Official vendor documentation; accessed 2026-09-11 | It is an application framework option, not an MCP or native interoperability standard. |
| Cloudflare Agents provides durable-agent state/client APIs, and its chat layer documents resumable streams and typed data parts. | [Cloudflare Agents API](https://developers.cloudflare.com/agents/runtime/agents-api/) and [chat agents](https://developers.cloudflare.com/agents/communication-channels/chat/chat-agents/) | Last updated 2026-08-04 and 2026-08-20; accessed 2026-09-11 | Requires Cloudflare Durable Objects and does not supply a generic generated-component security model. |

The associated local Guth decision and workspace receipts are implementation evidence, not external-source claims; their paths are stated in [the field guide](FIELD_GUIDE.md).
