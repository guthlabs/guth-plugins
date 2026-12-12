# Sources: Guth Agent Security

Retrieved 2026-09-11 from the captured official-source batch. Claims below are general defensive guidance. The Guth procedure is explicitly proposed, not evidence of deployed controls.

| Claim | Source |
| --- | --- |
| Prompt injection can be direct or indirect, and RAG/fine-tuning do not fully mitigate it. | [OWASP LLM01: Prompt Injection](https://genai.owasp.org/llmrisk/llm01-prompt-injection/) (batch `430c5292e08d1720`, captured 2026-09-11) |
| Excessive functionality or permissions can let manipulated model output cause harmful actions. | [OWASP LLM06: Excessive Agency](https://genai.owasp.org/llmrisk/llm062025-excessive-agency/) (batch `5b2cde247c42322e`, captured 2026-09-11) |
| Authentication establishes a claimant's identity and requires deliberate authenticator handling. | [OWASP Authentication Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Authentication_Cheat_Sheet.html) (batch `c5f1b11d42f463dc`, captured 2026-09-11) |
| Session state carries identity/authorization across requests and needs dedicated management. | [OWASP Session Management Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Session_Management_Cheat_Sheet.html) (batch `7fa0f5ed50b53921`, captured 2026-09-11) |
| OAuth identity scopes do not control database access; RLS can enforce access using OAuth token/client context. | [Supabase token security and RLS](https://supabase.com/docs/guides/auth/oauth-server/token-security) (batch `f9243d94d1882c07`, captured 2026-09-11) |

## Scope note

These sources do not prove a Guth application, plugin, MCP server, session validator, or database policy implements any listed control. Verify the target source and runtime separately.