# ADR-002: Python (`uv`) Shared Core for Backend, CLI, and Domain MCP

- **Status:** Accepted
- **Date:** 2026-12-11

## Context
TELCO RISE requires Salesforce metadata/API orchestration, JavaScript QCP & Apex static analysis, dependency graph algorithms, AI/LLM structured outputs, and exact financial equivalence math - served across a CLI, MCP server, and future FastAPI + SvelteKit web console.

## Options Considered
1. **Python (`uv` + Pydantic v2 + Typer + FastAPI + NetworkX + FastMCP)** paired with SvelteKit + Svelte Flow (`@xyflow/svelte`) on the frontend.
2. **TypeScript / Node.js** monorepo sharing Zod schemas across Fastify, CLI, MCP, and SvelteKit.
3. **Go or Java** backend services.

## Decision
Adopt **Option 1 (Python `uv` shared core)**. All interfaces (`rise` CLI, FastAPI, `rise-mcp`) import a single typed Python package (`telco_rise`) with `pydantic` v2 contracts and `decimal.Decimal` arithmetic.

## Consequences
- Native `decimal.Decimal` prevents floating-point drift in quote equivalence.
- Direct compatibility with `networkx`, `LangGraph`, `FastMCP`, and `CumulusCI`.
- Two-language repository once SvelteKit (`apps/web/`) is introduced; mitigated by strict Pydantic-to-OpenAPI/JSON Schema contracts.
