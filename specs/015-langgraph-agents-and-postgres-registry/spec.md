# Spec 015: LangGraph AI Agent Workforce, Knowledge Index & Dual-Backend Registry

- **Status:** Completed (Verified 2026-12-11)
- **Goal:**
  1. Implement `LangGraph` Control Tower workflow (`src/telco_rise/agents/workforce.py`) coordinating Discovery, Catalog Architect, Pricing Architect, Financial Assurance, and Human-Approval Gate nodes with PII-redacted LLM adapter (OpenAI/Anthropic/Gemini + deterministic offline fallback).
  2. Upgrade `MigrationRegistry` to SQLAlchemy supporting both SQLite and PostgreSQL (`RISE_DATABASE_URL`), plus a `KnowledgeIndex` over `skills/` and `docs/` (`pgvector`-ready + deterministic local similarity).
