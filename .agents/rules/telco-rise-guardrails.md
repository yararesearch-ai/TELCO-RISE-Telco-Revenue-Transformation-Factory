# TELCO RISE Architectural Guardrails

- **No TMAX dependency:** Keep all CLI, MCP, and Skills layers vendor-free and repo-owned (`ADR-001`).
- **Scope discipline:** Prioritize P0 Enterprise Connectivity features (`ADR-003`) before P1/P2 capabilities.
- **Deterministic vs. AI boundary:** Separate deterministic AST/metadata parsing (`auto_deterministic`) from AI-assisted redesign proposals (`human_guided_proposal`) (`ADR-004`).
- **Data governance:** Never commit `.env`, `.sf/`, `.sfdx/`, credentials, or customer metadata exports. Redact PII and commercial pricing payloads before sending context to external LLMs.
- **Separation of skill layers:** `.agents/` holds development workflow rules/templates for coding agents; `skills/` (when created) holds TELCO RISE product skills.
- **Temporary outputs:** Write scratch exports, generated reports, and logs to `.agent-runtime/` (gitignored), never inside `src/`.
